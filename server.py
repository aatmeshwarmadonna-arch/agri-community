import http.server
import socketserver
import json
import sqlite3
import os
from datetime import datetime

PORT = int(os.environ.get('PORT', 8000))
DB_FILE = 'agri_community_v2.db'  # New version for clean schema

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # Enable Dictionary-like access to rows
    conn.row_factory = sqlite3.Row
    
    c.execute('''CREATE TABLE IF NOT EXISTS posts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  title TEXT, 
                  category TEXT, 
                  summary TEXT,
                  content TEXT, 
                  author TEXT, 
                  author_role TEXT,
                  date TEXT, 
                  image TEXT,
                  likes INTEGER DEFAULT 0,
                  views INTEGER DEFAULT 0)''')
    
    # Check for Seeds
    c.execute('SELECT count(*) FROM posts')
    if c.fetchone()[0] == 0:
        print("🌱 Seeding database with premium content...")
        initial_posts = [
            (
                "Drought-Resistant Wheat: A 2026 Breakthrough", 
                "Crop Science", 
                "New genetic variants are showing 40% higher yields in arid conditions.",
                "Recent field trials in the Midwest have demonstrated that the 'Ceres-X' wheat variant can maintain structural integrity even with 30% less water intake. This breakthrough, led by the Global Agri-Tech Consortium, utilizes CRISPR gene-editing to optimize stomatal closure rates.", 
                "Dr. Sarah Chen", 
                "Lead Researcher",
                "Feb 14, 2026", 
                "https://images.unsplash.com/photo-1574943320219-553eb213f72d?ixlib=rb-1.2.1&auto=format&fit=crop&w=800&q=80",
                124, 1502
            ),
            (
                "Precision Agriculture: Drone Mapping Guide", 
                "Technology", 
                "How to use multispectral imaging to detect soil deficiencies before they spread.",
                "Multispectral imaging is no longer just for large industrial farms. With the cost of enthusiast drones dropping under $500, small-holder farmers can now monitor Nitrogen levels (NDVI) weekly. This guide covers the best budget drones for 2026.", 
                "Marcus Jensen", 
                "Agri-Tech Analyst",
                "Feb 12, 2026", 
                "https://images.unsplash.com/photo-1586771107445-d3ca888129ff?ixlib=rb-1.2.1&auto=format&fit=crop&w=800&q=80",
                89, 843
            ),
            (
                "Organic Pest Solutions for Apple Orchards", 
                "Pest Management", 
                "Moving beyond chemical sprays with integrated pollinator pathways.",
                "The codling moth remains a primary threat, but 2025 field studies show that introducing parasitic wasps (trichogramma) alongside pheromone disruption ties yielded a 95% reduction in crop damage without a single chemical spray.", 
                "Elena Rodriguez", 
                "Organic Specialist",
                "Feb 08, 2026", 
                "https://images.unsplash.com/photo-1628352081506-83c43123ed6d?ixlib=rb-1.2.1&auto=format&fit=crop&w=800&q=80",
                256, 3201
            )
        ]
        c.executemany('''INSERT INTO posts 
                         (title, category, summary, content, author, author_role, date, image, likes, views) 
                         VALUES (?,?,?,?,?,?,?,?,?,?)''', initial_posts)
        conn.commit()
    conn.close()

class CommunityHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', '*')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

    def do_GET(self):
        if self.path == '/api/posts':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute('SELECT * FROM posts ORDER BY id DESC')
            rows = c.fetchall()
            posts = [dict(row) for row in rows]
            conn.close()
            self.wfile.write(json.dumps(posts).encode())
            
        else:
            return http.server.SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data)

        if self.path == '/api/posts':
            try:
                conn = sqlite3.connect(DB_FILE)
                c = conn.cursor()
                
                # Auto-generate summary if not provided
                summary = data.get('summary', data['content'][:100] + "...")
                date_str = datetime.now().strftime("%b %d, %Y")
                image_url = data.get('image') or "https://images.unsplash.com/photo-1500382017468-9049fed747ef"
                
                c.execute('''INSERT INTO posts 
                           (title, category, summary, content, author, author_role, date, image, likes, views) 
                           VALUES (?,?,?,?,?,?,?,?,0,0)''',
                          (data['title'], data['category'], summary, data['content'], title_case(data['author']), "Community Researcher", date_str, image_url))
                conn.commit()
                new_id = c.lastrowid
                conn.close()
                
                self.send_response(201)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'id': new_id}).encode())
            except Exception as e:
                print(e)
                self.send_error(500)

        elif self.path == '/api/like':
            try:
                post_id = data.get('id')
                conn = sqlite3.connect(DB_FILE)
                c = conn.cursor()
                c.execute('UPDATE posts SET likes = likes + 1 WHERE id = ?', (post_id,))
                conn.commit()
                
                # Fetch new count
                c.execute('SELECT likes FROM posts WHERE id = ?', (post_id,))
                new_count = c.fetchone()[0]
                conn.close()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'likes': new_count}).encode())
            except Exception as e:
                print(e)
                self.send_error(500)

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

def title_case(s):
    return ' '.join(word.title() for word in s.split())

if __name__ == '__main__':
    init_db()
    
    # Try to find a free port or just reuse
    socketserver.TCPServer.allow_reuse_address = True
    print(f"Server started at http://localhost:{PORT}")
    try:
        with socketserver.TCPServer(("", PORT), CommunityHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
