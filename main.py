from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List



app = FastAPI(title="Library API")


class BookCreate(BaseModel):
    title: str
    author: str
    year: int
    available: bool = True
    
class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    year: Optional[int] = None
    available: bool = True

class Book(BaseModel):
    id:int
    book:BookCreate

# in memory fake database
books_db = {}
book_id_counter = 1

@app.post("/books", response_model=BookCreate, status_code=status.HTTP_201_CREATED)
async def create_book(book_in:BookCreate):
    global book_id_counter
    
    new_book = {
        "id": book_id_counter,
        "title": book_in.title,
        "author": book_in.author,
        "year": book_in.year,
        "available":book_in.available
    }
    
    books_db[book_id_counter] = new_book
    book_id_counter += 1
    return new_book


@app.get("/books", response_model=List[BookCreate], status_code=status.HTTP_200_OK)
async def list_books():
    return list(books_db.values())

@app.get("/books/{book_id}", response_model=List[BookCreate], status_code=status.HTTP_200_OK)
async def get_book_details(book_id: int):
    if book_id not in books_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with ID {book_id} not found."
        )
    book = books_db[book_id]
    return book
