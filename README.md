# 🕸️ Concurrent Graph Crawler

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Persisted-47A248?logo=mongodb&logoColor=white)
![Concurrency](https://img.shields.io/badge/Architecture-Multi--threaded-red)
![Status](https://img.shields.io/badge/Status-Production_Ready-success)

A high-throughput, concurrent, I/O-bound web crawler built from scratch in Python. Designed to safely traverse web graphs at scale while demonstrating deep understanding of multithreading, synchronization primitives, and data persistence.

---

## ⚡ System Architecture

This engine operates on a **Master-Worker concurrency model**, optimized to bypass the Python Global Interpreter Lock (GIL) during heavy network I/O windows. 

* **Orchestration Engine:** The main thread initializes the environment, orchestrates worker thread lifecycles, and blocks execution until the synchronized queue is fully depleted or the crawl limits are reached.
* **Thread-Safe State Management:** Utilizes strict mutual exclusion (`threading.Lock`) to safeguard the `visited_urls` tracking structure, entirely eliminating data races during concurrent read/write operations.
* **Synchronized Distribution:** Implements a timeout-backed thread-safe queue (`queue.Queue`) to distribute discovered nodes, preventing worker deadlocks and CPU starvation.
* **Data Pipeline:** Streamlines unstructured HTML graph data directly into a structured MongoDB NoSQL cluster for downstream ML or backend utilization.

## ✨ Key Features

- **True Concurrency:** Spawns multiple worker threads that operate in parallel, maximizing network throughput and minimizing total graph traversal time.
- **Web Ethics Protocol:** Features a built-in `urllib.robotparser` to strictly adhere to target domain `robots.txt` rules, coupled with configurable politeness delays to prevent accidental DoS behavior.
- **Fault Tolerance:** Robust exception handling and connection timeouts ensure the crawler continues operating even if individual worker threads encounter dead links, massive file streams, or server hangs.
- **Secure Configuration:** Environment-variable-driven architecture ensures zero hardcoded database credentials.

---

## 🛠️ Prerequisites

Before you begin, ensure you have the following installed:
* [Python 3.8+](https://www.python.org/downloads/)
* A [MongoDB Atlas](https://www.mongodb.com/atlas/database) account or a local MongoDB instance.

## 🚀 Installation & Setup

**1. Clone the repository**
```bash
git clone [https://github.com/YOUR_GITHUB_USERNAME/concurrent-graph-crawler.git](https://github.com/YOUR_GITHUB_USERNAME/concurrent-graph-crawler.git)
cd concurrent-graph-crawler
```

**2. Create and activate a virtual environment**
```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Configure Environment Variables**
Create a `.env` file in the root directory of the project. Do not commit this file to version control.
```bash
# Inside your .env file
MONGO_URI=mongodb+srv://<username>:<password>@cluster0.mongodb.net/
```

---

## 💻 Usage

Run the crawler from your command line. The tool is highly dynamic, allowing you to pass the target URL, thread count, and crawl limits as direct arguments.

**Basic Run (Defaults to 4 threads, 15 pages):**
```bash
python main.py [https://quotes.toscrape.com/](https://quotes.toscrape.com/)
```

**Advanced Run (Custom limits):**
```bash
python main.py [https://quotes.toscrape.com/](https://quotes.toscrape.com/) --threads 8 --pages 100
```

### Command Line Arguments
| Argument | Type | Default | Description |
| :--- | :---: | :---: | :--- |
| `url` | `string` | **Required** | The starting target URL for the web graph. |
| `--threads` | `int` | `4` | Number of concurrent worker threads to spawn. |
| `--pages`| `int` | `15` | The absolute maximum number of unique pages to crawl before terminating. |

---

## 🗄️ Data Persistence Preview

Extracted graph data is instantly piped to the `crawler_database` -> `scraped_pages` collection in MongoDB. The schema looks like this:

```json
{
  "_id": { "$oid": "64f1a2b3..." },
  "url": "[https://quotes.toscrape.com/tag/deep-thoughts/](https://quotes.toscrape.com/tag/deep-thoughts/)",
  "domain": "quotes.toscrape.com",
  "title": "Quotes to Scrape",
  "scraped_at": { "$date": "2026-06-17T10:00:00Z" },
  "outbound_links_count": 14
}
```

---
*Developed by Nitin*