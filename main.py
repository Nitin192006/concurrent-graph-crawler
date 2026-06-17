import threading
import queue
import time
from urllib.parse import urlparse, urljoin
import urllib.robotparser
import logging
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient
from datetime import datetime
import os
import argparse
from dotenv import load_dotenv


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(threadName)s] %(levelname)s: %(message)s',
    datefmt='%H:%M:%S'
)

class MultiThreadedCrawler:
    def __init__(self, start_url, mongo_uri, max_threads=5, max_pages=20):
        self.start_url = start_url
        self.domain = urlparse(start_url).netloc
        self.max_pages = max_pages
        
        try:
            self.db_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
            self.db = self.db_client["crawler_database"]
            self.collection = self.db["scraped_pages"]
            self.db_client.admin.command('ping')
            logging.info("Successfully connected to MongoDB.")
        except Exception as e:
            logging.error(f"Failed to connect to MongoDB: {e}")
            raise

        self.rp = urllib.robotparser.RobotFileParser()
        self.rp.set_url(f"{urlparse(start_url).scheme}://{self.domain}/robots.txt")
        try:
            self.rp.read()
        except Exception:
            pass
        
        self.url_queue = queue.Queue()
        self.url_queue.put(start_url)
        
        self.visited_lock = threading.Lock()
        self.visited_urls = set()
        
        self.threads = []
        self.max_threads = max_threads

    def fetch_and_parse(self, url):
        if not self.rp.can_fetch("*", url):
            logging.warning(f"Robots.txt blocked: {url}")
            return []
            
        try:
            response = requests.get(url, timeout=5)
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.text, 'html.parser')
            links = []
            
            for anchor in soup.find_all('a', href=True):
                absolute_url = urljoin(url, anchor['href'])
                if urlparse(absolute_url).netloc == self.domain:
                    links.append(absolute_url)
            
            page_title = soup.title.string.strip() if soup.title and soup.title.string else "No Title"
            
            document = {
                "url": url,
                "domain": self.domain,
                "title": page_title,
                "scraped_at": datetime.utcnow(),
                "outbound_links_count": len(links)
            }
            
            self.collection.insert_one(document)
            logging.info(f"Saved to DB: {page_title[:30]}...")

            return links
        except Exception as e:
            logging.error(f"Error crawling {url}: {e}")
            return []

    def worker(self):
        while True:
            with self.visited_lock:
                if len(self.visited_urls) >= self.max_pages:
                    break
            
            try:
                url = self.url_queue.get(timeout=2)
            except queue.Empty:
                continue

            with self.visited_lock:
                if url in self.visited_urls or len(self.visited_urls) >= self.max_pages:
                    self.url_queue.task_done()
                    continue
                self.visited_urls.add(url)
                
            time.sleep(0.5)
            discovered_links = self.fetch_and_parse(url)

            for link in discovered_links:
                with self.visited_lock:
                    if link not in self.visited_urls:
                        self.url_queue.put(link)

            self.url_queue.task_done()

    def start(self):
        start_time = time.time()
        logging.info(f"Starting crawler on domain: {self.domain} with {self.max_threads} threads...")
        
        for i in range(self.max_threads):
            t = threading.Thread(target=self.worker, name=f"Worker-{i+1}")
            t.daemon = True
            self.threads.append(t)
            t.start()

        for t in self.threads:
            t.join()

        logging.info(f"Crawl finished in {time.time() - start_time:.2f} seconds.")
        logging.info(f"Total unique pages visited: {len(self.visited_urls)}")

if __name__ == "__main__":
    load_dotenv()
    
    parser = argparse.ArgumentParser(description="Multithreaded Web Crawler")
    parser.add_argument("url", help="The starting URL to crawl", type=str)
    parser.add_argument("--threads", help="Number of worker threads", type=int, default=4)
    parser.add_argument("--pages", help="Maximum pages to crawl", type=int, default=15)
    
    args = parser.parse_args()
    
    MONGO_URI = os.getenv("MONGO_URI")
    
    if not MONGO_URI:
        logging.error("MONGO_URI not found. Please create a .env file with your connection string.")
        exit(1)
    
    crawler = MultiThreadedCrawler(
        start_url=args.url, 
        mongo_uri=MONGO_URI, 
        max_threads=args.threads, 
        max_pages=args.pages
    )
    crawler.start()