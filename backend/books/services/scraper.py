"""
Web scraping service for extracting book data using Selenium.
"""
import re
import time
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from bs4 import BeautifulSoup
from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class ScrapedBook:
    """Data class for scraped book information."""
    title: str
    author: str
    description: str = ""
    rating: Optional[float] = None
    reviews_count: int = 0
    url: str = ""
    genre: str = ""
    cover_image_url: str = ""


class ScraperService:
    """
    Service for scraping book information from various sources.
    Uses Selenium for dynamic content and BeautifulSoup for parsing.
    """
    
    # Sample book data for when scraping is not available
    SAMPLE_BOOKS = [
        {
            "title": "To Kill a Mockingbird",
            "author": "Harper Lee",
            "description": "A novel about the serious issues of rape and racial inequality told through the eyes of young Scout Finch. The book is renowned for its warmth and humor, despite the fact that it deals with serious topics like rape and racial inequality.",
            "rating": 4.27,
            "reviews_count": 5428920,
            "url": "https://www.goodreads.com/book/show/8227787-to-kill-a-mockingbird",
            "genre": "Fiction",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1618357733i/8227787.jpg"
        },
        {
            "title": "1984",
            "author": "George Orwell",
            "description": "A dystopian novel set in a totalitarian society ruled by Big Brother. The story follows Winston Smith, a low-ranking member of the Party, who secretly hates the Party and dreams of rebellion against the totalitarian state.",
            "rating": 4.19,
            "reviews_count": 2980000,
            "url": "https://www.goodreads.com/book/show/5470.1984",
            "genre": "Dystopian",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1696560257i/5470.jpg"
        },
        {
            "title": "Pride and Prejudice",
            "author": "Jane Austen",
            "description": "A romantic novel following the character development of Elizabeth Bennet, the dynamic protagonist, and her relationship with Mr. Darcy. The story deals with issues of manners, morality, and marriage in the landed gentry of the British Regency.",
            "rating": 4.27,
            "reviews_count": 2910000,
            "url": "https://www.goodreads.com/book/show/1885.Pride_and_Prejudice",
            "genre": "Romance",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1685638365i/1885.jpg"
        },
        {
            "title": "The Great Gatsby",
            "author": "F. Scott Fitzgerald",
            "description": "A novel set in the Jazz Age that tells the story of the mysteriously wealthy Jay Gatsby and his love for the beautiful Daisy Buchanan. It explores themes of decadence, idealism, social upheaval, and excess.",
            "rating": 3.92,
            "reviews_count": 4100000,
            "url": "https://www.goodreads.com/book/show/64397.The_Great_Gatsby",
            "genre": "Literary Fiction",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1685638365i/64397.jpg"
        },
        {
            "title": "One Hundred Years of Solitude",
            "author": "Gabriel García Márquez",
            "description": "A landmark novel that tells the multi-generational story of the Buendía family. It is considered one of the most significant works of the magical realism literary movement.",
            "rating": 4.12,
            "reviews_count": 752000,
            "url": "https://www.goodreads.com/book/show/320.One_Hundred_Years_of_Solitude",
            "genre": "Magical Realism",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1696560257i/320.jpg"
        },
        {
            "title": "The Catcher in the Rye",
            "author": "J.D. Salinger",
            "description": "A story about teenage alienation and loss of innocence. Holden Caulfield, a troubled teenager, narrates his experiences in New York City after being expelled from prep school.",
            "rating": 3.81,
            "reviews_count": 2750000,
            "url": "https://www.goodreads.com/book/show/5107.The_Catcher_in_the_Rye",
            "genre": "Coming of Age",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1685638365i/5107.jpg"
        },
        {
            "title": "Brave New World",
            "author": "Aldous Huxley",
            "description": "A dystopian novel set in a futuristic World State where citizens are genetically modified and conditioned for social stability. It explores themes of individuality, technology, and the nature of happiness.",
            "rating": 4.01,
            "reviews_count": 1650000,
            "url": "https://www.goodreads.com/book/show/5139.Brave_New_World",
            "genre": "Dystopian",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1696560257i/5139.jpg"
        },
        {
            "title": "The Lord of the Rings",
            "author": "J.R.R. Tolkien",
            "description": "An epic high-fantasy novel about the quest to destroy the One Ring. The story follows hobbit Frodo Baggins and his companions as they journey through Middle-earth to destroy the Ring.",
            "rating": 4.52,
            "reviews_count": 2650000,
            "url": "https://www.goodreads.com/book/show/34673122-the-lord-of-the-rings",
            "genre": "Fantasy",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1696560257i/34673122.jpg"
        },
        {
            "title": "Harry Potter and the Sorcerer's Stone",
            "author": "J.K. Rowling",
            "description": "The first book in the Harry Potter series. A young wizard discovers his magical heritage and begins his education at Hogwarts School of Witchcraft and Wizardry.",
            "rating": 4.48,
            "reviews_count": 9200000,
            "url": "https://www.goodreads.com/book/show/3.Harry_Potter_and_the_Sorcerer_s_Stone",
            "genre": "Fantasy",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1696560257i/3.jpg"
        },
        {
            "title": "The Hitchhiker's Guide to the Galaxy",
            "author": "Douglas Adams",
            "description": "A comedic science fiction series about the misadventures of Arthur Dent, who survives the destruction of Earth. The book combines humor with philosophical insights about the universe.",
            "rating": 4.22,
            "reviews_count": 2100000,
            "url": "https://www.goodreads.com/book/show/386162.The_Hitchhiker_s_Guide_to_the_Galaxy",
            "genre": "Science Fiction",
            "cover_image_url": "https://images-na.ssl-images-amazon.com/images/S/compressed.photo.goodreads.com/books/1696560257i/386162.jpg"
        },
    ]
    
    def __init__(self):
        self.driver = None
        self.use_selenium = False
    
    def _init_selenium(self) -> bool:
        """Initialize Selenium WebDriver."""
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            from webdriver_manager.chrome import ChromeDriverManager
            
            options = Options()
            options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            
            self.driver = webdriver.Chrome(
                service=Service(ChromeDriverManager().install()),
                options=options
            )
            self.use_selenium = True
            return True
        except Exception as e:
            logger.warning(f"Selenium not available: {e}")
            return False
    
    def _close_selenium(self):
        """Close Selenium WebDriver."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
    
    def scrape_goodreads(self, url: str) -> Optional[ScrapedBook]:
        """Scrape book information from Goodreads."""
        if not self.use_selenium:
            if not self._init_selenium():
                return None
        
        try:
            self.driver.get(url)
            time.sleep(3)  # Wait for dynamic content
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            title_elem = soup.select_one('h1.Text.Text--title1')
            author_elem = soup.select_one('a.AuthorLink')
            description_elem = soup.select_one('div.BookPageMetadataSection__description')
            rating_elem = soup.select_one('div.BookPageMetadataSection__ratingBreakdown')
            reviews_elem = soup.select_one('span.Text.Text--body3')
            
            title = title_elem.text.strip() if title_elem else ""
            author = author_elem.text.strip() if author_elem else ""
            description = description_elem.text.strip() if description_elem else ""
            
            # Parse rating
            rating = None
            if rating_elem:
                rating_text = rating_elem.text
                rating_match = re.search(r'(\d+\.\d+)', rating_text)
                if rating_match:
                    rating = float(rating_match.group(1))
            
            return ScrapedBook(
                title=title,
                author=author,
                description=description,
                rating=rating,
                url=url
            )
        except Exception as e:
            logger.error(f"Error scraping Goodreads: {e}")
            return None
    
    def scrape_open_library(self, query: str) -> List[ScrapedBook]:
        """Scrape books from Open Library API."""
        import requests
        
        try:
            search_url = f"https://openlibrary.org/search.json?q={query}"
            response = requests.get(search_url, timeout=10)
            data = response.json()
            
            books = []
            for doc in data.get('docs', [])[:10]:
                work_key = doc.get('key', '')
                work_path = work_key if str(work_key).startswith('/works/') else f"/works/{work_key}"
                book = ScrapedBook(
                    title=doc.get('title', ''),
                    author=', '.join(doc.get('author_name', [])),
                    description=f"Published by {', '.join(doc.get('publisher', []))}. "
                                f"First published in {doc.get('first_publish_year', 'Unknown')}.",
                    rating=None,
                    reviews_count=0,
                    url=f"https://openlibrary.org{work_path}" if work_key else "",
                    cover_image_url=f"https://covers.openlibrary.org/b/id/{doc.get('cover_i', '')}-M.jpg"
                )
                books.append(book)
            
            return books
        except Exception as e:
            logger.error(f"Error scraping Open Library: {e}")
            return []
    
    def get_sample_books(self) -> List[ScrapedBook]:
        """Return sample book data (used when scraping is not available)."""
        return [
            ScrapedBook(**book_data) for book_data in self.SAMPLE_BOOKS
        ]
    
    def scrape_book(self, url: str = None, title: str = None, author: str = None) -> Optional[ScrapedBook]:
        """Scrape a single book from URL or search by title/author."""
        if url:
            if 'goodreads' in url:
                return self.scrape_goodreads(url)
            # Try Open Library for any URL
            return None
        
        if title or author:
            books = self.scrape_open_library(title or author)
            if books:
                return books[0]
        
        return None
    
    def scrape_multiple(self, urls: List[str]) -> List[ScrapedBook]:
        """Scrape multiple books from URLs."""
        books = []
        for url in urls:
            book = self.scrape_book(url)
            if book:
                books.append(book)
        return books
    
    def __del__(self):
        """Cleanup Selenium driver."""
        self._close_selenium()
