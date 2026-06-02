import json

from langchain_core.messages import BaseMessage, ToolMessage, SystemMessage, AIMessage, HumanMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from tools import tools_list, tools_by_name
from typing import TypedDict, Annotated, Literal, Optional
from langgraph.graph.message import add_messages
import warnings
warnings.filterwarnings("ignore")

load_dotenv(dotenv_path=r".env")

# ── Model & Tools ────────────────────────────────────────────────────────────
llm: ChatOpenAI = ChatOpenAI(model="gpt-4o-mini")
model_with_tools: ChatOpenAI = llm.bind_tools(tools_list)

# ── Vektör Veritabanı ────────────────────────────────────────────────────────
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma(
    collection_name="lezzet_kapisi",
    embedding_function=embeddings,
    persist_directory="./lezzet_kapisi_db",
)

# similarity_search_with_relevance_scores → 0: alakasız, 1: çok alakalı
# Bu eşiğin ÜSTÜNDEKI chunk'lar kullanılır
RAG_RELEVANCE_THRESHOLD = 0.55  # Düşürülmüş: daha fazla chunk yakalanır


# ── TypedDict'ler ─────────────────────────────────────────────────────────────
class FoodItem(TypedDict):
    active: bool
    averageLike: float
    business_id: str
    category_ids: list[str]
    count_command: int
    food_description: str
    food_name: str
    food_photo_url: str
    food_price: float
    menu_id: str
    price_performance: float


class BusinessItem(TypedDict):
    business_id: str
    business_name: str
    business_name_lower: str
    profile_photo: str
    description: str
    city: str
    email: str
    average_star: float
    count_comments: int
    count_star: int
    total_star: float


class CategoryItem(TypedDict):
    category_id: str
    category_name: str


class CityItem(TypedDict):
    plate: str
    city_name: str


ResponseType = Literal[
    "text", "category_list", "food_list", "business_list",
    "mixed", "error", "city_list", "comparison_food", "comparison_business"
]


class FinalResponse(TypedDict, total=False):
    type: ResponseType
    text: Optional[str]
    foods: Optional[list[FoodItem]]
    businesses: Optional[list[BusinessItem]]
    categories: Optional[list[CategoryItem]]
    cities: Optional[list[CityItem]]
    error: Optional[str]


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    final_response: Optional[FinalResponse]
    used_tools: list[str]
    rag_context: Optional[str]


# ── Query Expansion (Türkçe NLP boşluğunu kapatır) ───────────────────────────
def expand_query(query: str) -> str:
    """
    Kısa veya soyut Türkçe soruları embedding'e daha uygun hale getirir.
    LLM ile sorguyu genişletir; daha fazla semantik örtüşme sağlar.
    """
    prompt = f"""Aşağıdaki kullanıcı sorusunu, bir vektör veritabanında arama yapabilmek için 
3-5 farklı şekilde ifade et. Her ifadeyi virgülle ayır. Türkçe yaz. 
Sadece ifadeleri yaz, başka bir şey ekleme.

Soru: {query}"""
    response = llm.invoke([SystemMessage(content=prompt)])
    expanded = f"{query}, {response.content}"
    print(f"[RAG] Genişletilmiş sorgu: {expanded[:120]}...")
    return expanded


# ── RAG Node ──────────────────────────────────────────────────────────────────
def rag_check_node(state: AgentState) -> AgentState:
    """
    Kullanıcı mesajını vektör DB'de arar.
    Uyumlu chunk varsa rag_context'e yazar, yoksa boş bırakır.

    Düzeltmeler:
    - similarity_search_with_relevance_scores → yüksek score = iyi eşleşme (eski kod tersine çeviriyordu)
    - k=6 ile daha fazla aday getirilir
    - Query expansion ile Türkçe semantik boşluk kapatılır
    """
    last_message: HumanMessage = state["messages"][-1]
    query = last_message.content

    # Önce orijinal sorgu ile dene
    results = vectorstore.similarity_search_with_relevance_scores(query, k=6)

    # Eşiği geçemeyen sonuç varsa query expansion ile tekrar dene
    best_score = max((score for _, score in results), default=0)
    if best_score < RAG_RELEVANCE_THRESHOLD:
        print(f"[RAG] Orijinal sorgu yeterli değil (max score: {best_score:.2f}), query expansion deneniyor...")
        expanded_query = expand_query(query)
        results = vectorstore.similarity_search_with_relevance_scores(expanded_query, k=6)

    # Eşiğin üstündeki chunk'ları topla
    relevant_chunks = [
        doc.page_content
        for doc, score in results
        if score >= RAG_RELEVANCE_THRESHOLD
    ]

    # Debug: tüm sonuçları göster
    print(f"[RAG] Sonuçlar:")
    for doc, score in results:
        flag = "✅" if score >= RAG_RELEVANCE_THRESHOLD else "❌"
        print(f"  {flag} score={score:.3f} | {doc.page_content[:60]}...")

    if relevant_chunks:
        context = "\n\n".join(relevant_chunks)
        print(f"[RAG] ✅ {len(relevant_chunks)} uyumlu chunk bulundu → rag_response_node")
        return {"rag_context": context}
    else:
        print("[RAG] ❌ Uyumlu chunk yok → model node")
        return {"rag_context": None}


def rag_route_edge(state: AgentState) -> str:
    """RAG context varsa rag_response'a, yoksa model'e git."""
    if state.get("rag_context"):
        return "rag_response"
    return "model"


# ── RAG Response Node ─────────────────────────────────────────────────────────
def rag_response_node(state: AgentState) -> AgentState:
    """Vektör DB'den gelen context'e göre cevap üretir, tool kullanmaz."""
    last_message = state["messages"][-1]
    context = state["rag_context"]

    prompt = f"""Aşağıdaki bilgileri kullanarak kullanıcının sorusunu yanıtla.
Sadece verilen bilgilere dayan. Bilgi dışına çıkma.
Türkçe, kısa ve samimi yaz. Link veya ID gösterme.

Bilgiler:
{context}

Soru: {last_message.content}
"""
    response: AIMessage = llm.invoke([SystemMessage(content=prompt)])

    final_response: FinalResponse = {
        "type": "text",
        "text": response.content,
    }
    return {"final_response": final_response}


# ── Model Node ────────────────────────────────────────────────────────────────
def call_model_node(state: AgentState) -> AgentState:
    system_message = SystemMessage(
        content="""Sen yardımcı bir yemek asistanısın. Sana verilen tool'ları kullanabilirsin.

    PARALEL TOOL KULLANIMI:
    - Birden fazla bağımsız bilgiye aynı anda ihtiyaç varsa, tool'ları paralel çağır.
    - Birden fazla işletme için ayrı ayrı çağırmak yerine list parametresi kullan.
    - Örnek: get_business_id_by_name(names=["Aspava","Burger King","Köfteci Yusuf"]) → tek çağrıda tüm ID'ler.

    KARŞILAŞTIRMA AKIŞI - FOOD (KESİNLİKLE BU SIRAYA UY):
    Kullanıcı bir işletmeye ait farklı yemekleri kıyaslamak istediğinde de compare tool'larını kullan.
    Kullanıcı birden fazla işletmenin yemeklerini karşılaştırmak istediğinde (2, 3 veya daha fazla):
    Adım 1: get_business_id_by_name(names=["A","B","C",...]) → tüm business_id'leri tek çağrıda al
    Adım 2: İlgili food tool'u çağır → get_cheapest_foods_by_business(business_ids=["idA","idB","idC",...], k=1)
             → dönen food_list içindeki HER yemeğin menu_id'sini al
    Adım 3: compare_foods(menu_ids=["menuIdA","menuIdB","menuIdC",...]) → ZORUNLU SON ADIM
    YASAK: Adım 3'te get_business_by_id ASLA çağırma. Son adım her zaman compare_foods olmalı.

    KARŞILAŞTIRMA AKIŞI - BUSINESS:
    Kullanıcı birden fazla işletmeyi direkt karşılaştırmak istediğinde (2, 3 veya daha fazla):
    Adım 1: get_business_id_by_name(names=["A","B","C",...]) → tüm business_id'leri tek çağrıda al
    Adım 2: compare_businesses(business_ids=["idA","idB","idC",...]) → ZORUNLU SON ADIM
    YASAK: compare_businesses sonrası get_business_by_id ASLA çağırma.

    GENEL KURALLAR:
    - Gereksiz tool çağırma. Elinde ID varsa tekrar arama.
    - get_business_by_id'yi sadece kullanıcı tek bir işletmenin detayını istediğinde çağır.
    - Karşılaştırma akışında get_business_by_id çağırmak YASAKTIR."""
    )

    messages = state["messages"]
    final_response = state.get("final_response") or {}

    response: AIMessage = model_with_tools.invoke([system_message] + messages)

    if not response.tool_calls:
        final_response["text"] = response.content
        return {"messages": [response], "final_response": final_response}

    return {"messages": [response]}


# ── Should Continue Edge ──────────────────────────────────────────────────────
def should_continue_edge(state: AgentState) -> str:
    messages = state["messages"]
    if not messages:
        return "end"

    last_message: BaseMessage = messages[-1]
    tool_calls = getattr(last_message, "tool_calls", [])

    if tool_calls:
        return "continue"
    return "end"


# ── Tool Node ─────────────────────────────────────────────────────────────────
def call_tool_node(state: AgentState) -> AgentState:
    outputs: list[ToolMessage] = []
    final_response: Optional[FinalResponse] = state.get("final_response") or {}
    used_tools = state.get("used_tools") or []

    messages: list[BaseMessage] = state["messages"]
    if not messages:
        return {"messages": outputs}

    last_message: BaseMessage = messages[-1]
    tool_calls = getattr(last_message, "tool_calls", [])

    accumulated_foods: list = []
    accumulated_businesses: list = []

    if len(tool_calls) > 2:
        print("*******Paralel çağırım var*******")

    for tool_call in tool_calls:
        tool = tools_by_name.get(tool_call["name"])
        if not tool:
            raise ValueError(f"Tool {tool_call['name']} not found")

        print(tool.name)

        tool_args = tool_call["args"]
        tool_result = tool.invoke(tool_args)

        response_type = tool_result.get("type")
        data = tool_result.get("data", [])

        if response_type == "category_list":
            final_response = {"type": "category_list", "categories": data, "text": f"{len(data)} kategori listelendi."}
        elif response_type == "food_list":
            accumulated_foods.extend(data)
            final_response = {"type": "food_list", "foods": accumulated_foods, "text": f"{len(accumulated_foods)} yemek bulundu."}
        elif response_type == "business_list":
            accumulated_businesses.extend(data)
            final_response = {"type": "business_list", "businesses": accumulated_businesses, "text": f"{len(accumulated_businesses)} işletme listelendi."}
        elif response_type == "city_list":
            pass
        elif response_type == "comparison_business":
            final_response = {"type": "comparison_business", "businesses": data, "text": f"{len(data)} işletme karşılaştırılıyor"}
        elif response_type == "comparison_food":
            final_response = {"type": "comparison_food", "foods": data, "text": f"{len(data)} yemek karşılaştırılıyor"}

        outputs.append(ToolMessage(
            content=json.dumps(tool_result),
            name=tool_call["name"],
            tool_call_id=tool_call["id"]
        ))
        used_tools.append(tool_call["name"])

    return {"messages": outputs, "final_response": final_response, "used_tools": used_tools}


# ── Generate Response Node ────────────────────────────────────────────────────
def generate_response_node(state: AgentState) -> AgentState:
    final_response = state.get("final_response") or {}

    prompt = f"""
    Kullanıcıya aşağıdaki sonuçları doğal ve samimi bir dille ilet.
    Sakın ama sakın link gösterme.
    Id tarzı kritik bilgileri de sakın gösterme.
    Sonuçlar: {json.dumps(final_response, ensure_ascii=False)}

    Kısa ve arkadaşça bir mesaj yaz. Türkçe yaz.
    """

    response: AIMessage = llm.invoke([SystemMessage(content=prompt)])
    final_response["text"] = response.content

    return {"final_response": final_response}


# ── Graph ─────────────────────────────────────────────────────────────────────
graph_builder = StateGraph(AgentState)

graph_builder.add_node("rag_check", rag_check_node)
graph_builder.add_node("rag_response", rag_response_node)
graph_builder.add_node("model", call_model_node)
graph_builder.add_node("tools", call_tool_node)
graph_builder.add_node("response_generator", generate_response_node)

graph_builder.add_edge(START, "rag_check")
graph_builder.add_conditional_edges(
    "rag_check", rag_route_edge, {
        "rag_response": "rag_response",
        "model": "model",
    }
)
graph_builder.add_edge("rag_response", END)
graph_builder.add_edge("tools", "model")
graph_builder.add_conditional_edges(
    "model", should_continue_edge, {
        "continue": "tools",
        "end": "response_generator",
    }
)
graph_builder.add_edge("response_generator", END)

graph = graph_builder.compile()

if __name__ == "__main__":
    result = graph.invoke({
        "messages": [HumanMessage(content="Projeyi kim geliştirdi?")],
        "final_response": None,
        "rag_context": None,
        "used_tools": [],
    })

    print(result["final_response"])
    print(result["final_response"].get("text", ""))
    print(result.get("used_tools"))