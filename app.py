from fastapi import FastAPI
from pydantic import BaseModel
from  fastapi.middleware.cors import CORSMiddleware

from nl2sql import (
    nl_to_sql,
    execute_query,
    generate_natural_answer,
    generateTitle
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Question(BaseModel):
    pertanyaan: str

class Chat(BaseModel):
    data: str
    pertanyaan: str


@app.get('/')

def home():

    return {
        'message': 'NL2SQL API berjalan'
    }


@app.post('/ask')

def ask(data: Question):

    pertanyaan = data.pertanyaan
    sql = nl_to_sql(pertanyaan)
    try:
        data = execute_query(sql)
        response = generate_natural_answer(pertanyaan,data)
        return {
            'status': 'success',
            'pertanyaan': pertanyaan,
            'response': response,
            'data': sql
        }
    except Exception as e:
        return {
            'status': 'error',
            'data': str(e)
        }
        
@app.post('/title')

def title(chat:Chat):
    datastr = chat.data
    queStr = chat.pertanyaan
    try:
        generated = generateTitle(datastr, queStr)
        return {
            'status': 'success',
            'response': generated,
        }
    except Exception as e:
        return {
            'status': 'error',
            'data': str(e)
        }