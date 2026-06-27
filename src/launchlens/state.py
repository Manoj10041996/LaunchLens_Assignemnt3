from typing import Literal,Annotated,Optional
from pydantic import BaseModel
from langchain_core.messages import BaseMessage
import operator

class LaunchLensCust(BaseModel):
    # start
    user_query: str
    product_topic : str

    #Summarize nodes
    messages: Annotated[list[BaseMessage], operator.add] = []
    summary : Optional[str]=None

    #Router 
    intent : Optional[Literal["demand","pricing","reviews","full_report","followup","chitchat"]]=None

    #demand/supply/news nodes write
    demand_data :Optional[dict] = None
    supply_data: Optional[dict] = None
    news_data : Optional[dict] = None

    #agent nodes 
    analysis : Optional[str] = None

    # Verdict Nodes
    verdict: Optional[Literal["Go", "No-Go", "Niche"]] = None
    verdict_reasoning : Optional[str] = None

    class Config:
        arbitrary_types_allowed = True  # needed for BaseMessage type
