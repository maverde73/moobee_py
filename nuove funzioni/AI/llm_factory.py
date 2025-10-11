import os
import importlib

# backend locale → OpenAI
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

def make_chat(model: str, *, temperature: float = 0.0, **kwargs):

    # `model` qui è il nome OpenAI (es. "gpt-4.1-mini")
    return ChatOpenAI(model=model, temperature=temperature, **kwargs)

def make_embeddings(model:str, **kwargs):
     return OpenAIEmbeddings(model=model, **kwargs)