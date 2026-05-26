from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
import re


app = FastAPI(title="Library API")


class BookCreate(BaseModel):
    title: str = Field(..., min_length=1, description="Title is required")
    author: str = Field(..., min_length=1, description="Author is required")
    isbn: str = Field(..., description="ISBN must be exactly 10 or 13 digits")

    # Regular expression validation for 10 or 13 digit strings
    @field_validator('isbn')
    @classmethod
    def validate_isbn_pattern(cls, value: str) -> str:
        # Strip potential hyphens or spaces to ensure clean numeric evaluation
        clean_isbn = re.sub(r'[-\s]', '', value)
        if not re.match(r"^\d{10}$|^\d{13}$", clean_isbn):
            raise ValueError("ISBN must be exactly 10 or 13 digits.")
        return clean_isbn

class BorrowRequest(BaseModel):
    borrowed_by: str = Field(..., min_length=1, description="Name of the person borrowing")

class BookResponse(BaseModel):
    id: int
    title: str
    author: str
    isbn: str
    is_borrowed: bool
    borrowed_by: Optional[str] = None

    # Custom serializer layout logic to conditionally drop 'borrowed_by' if not borrowed
    model_config = {
        "json_encoders": {},
        "from_attributes": True
    }
    
    # We use FastAPI's built-in filtering or a custom response serialization strategy.
    # To strictly meet the requirement "borrowed_by is only shown if book is borrowed",
    # we can intercept the output model structure directly via custom endpoint responses,
    # or leverage standard serialization dict exclusion paths.

# 2. IN-MEMORY SIMULATED STORAGE

books_db = {}
book_id_counter = 1



# 3. ENDPOINTS


@app.post("/books", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
async def add_book(book_in: BookCreate):
    global book_id_counter
    
    # Business Rule: ISBN must be unique across records
    for book in books_db.values():
        if book["isbn"] == book_in.isbn:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"A book with ISBN '{book_in.isbn}' already exists."
            )
            
    new_book = {
        "id": book_id_counter,
        "title": book_in.title,
        "author": book_in.author,
        "isbn": book_in.isbn,
        "is_borrowed": False,
        "borrowed_by": None
    }
    
    books_db[book_id_counter] = new_book
    book_id_counter += 1
    return new_book


@app.get("/books", status_code=status.HTTP_200_OK)
async def list_books(is_borrowed: Optional[bool] = Query(None)):
    results = list(books_db.values())
    
    # Optional filtering state evaluation
    if is_borrowed is not None:
        results = [b for b in results if b["is_borrowed"] == is_borrowed]
        
    # Dynamically purge 'borrowed_by' field from payload response if book is available
    return [
        {k: v for k, v in book.items() if k != "borrowed_by"} if not book["is_borrowed"] else book 
        for book in results
    ]


@app.get("/books/{book_id}", status_code=status.HTTP_200_OK)
async def get_book_details(book_id: int):
    if book_id not in books_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with ID {book_id} not found."
        )
        
    book = books_db[book_id]
    if not book["is_borrowed"]:
        return {k: v for k, v in book.items() if k != "borrowed_by"}
    return book


@app.post("/books/{book_id}/borrow", response_model=BookResponse, status_code=status.HTTP_200_OK)
async def borrow_book(book_id: int, request: BorrowRequest):
    if book_id not in books_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with ID {book_id} not found."
        )
        
    book = books_db[book_id]
    
    # Business Rule: Cannot borrow a book that's already borrowed
    if book["is_borrowed"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Book is already borrowed by {book['borrowed_by']}."
        )
        
    book["is_borrowed"] = True
    book["borrowed_by"] = request.borrowed_by
    return book


@app.post("/books/{book_id}/return", status_code=status.HTTP_200_OK)
async def return_book(book_id: int):
    if book_id not in books_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with ID {book_id} not found."
        )
        
    book = books_db[book_id]
    
    # Business Rule: Cannot return a book that's not borrowed
    if not book["is_borrowed"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot return this book because it is not currently marked as borrowed."
        )
        
    book["is_borrowed"] = False
    book["borrowed_by"] = None
    
    # Return item dict dynamically scrubbing 'borrowed_by' key out to fulfill response condition
    return {k: v for k, v in book.items() if k != "borrowed_by"}
