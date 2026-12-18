import psycopg2
from psycopg2.extras import RealDictCursor
from jinja2 import Environment, FileSystemLoader
import os

def export_site():
    print("Starting static export for GitHub Pages...")

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("Export stopped: DATABASE_URL is required.")
        return 1
    
    # 1. Connect to local database
    try:
        conn = psycopg2.connect(database_url)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute('SELECT * FROM posts ORDER BY created_at DESC')
        posts = cur.fetchall()
        cur.close()
        conn.close()
    except Exception:
        # Never echo driver errors: they may include connection credentials.
        print("Export stopped: database connection or query failed.")
        return 1

    # 2. Setup Jinja2 Environment
    env = Environment(loader=FileSystemLoader('templates'))

    # 3. Render index.html (from neoscona.html)
    print("Rendering index.html...")
    index_template = env.get_template('neoscona.html')
    # index.html doesn't need posts but we pass empty just in case
    index_html = index_template.render(posts=[])
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(index_html)

    # 4. Render blog.html
    print("Rendering blog.html with live posts...")
    blog_template = env.get_template('blog.html')
    blog_html = blog_template.render(posts=posts)
    with open('blog.html', 'w', encoding='utf-8') as f:
        f.write(blog_html)

    # 5. Create CNAME
    print("Creating CNAME file...")
    with open('CNAME', 'w') as f:
        f.write('neoscona.xyz')

    print("\nExport Complete!")
    print("Files ready for GitHub Pages: index.html, blog.html, CNAME, static/")
    print("Note: Ensure your GitHub repository includes the 'static/' folder.")
    return 0

if __name__ == '__main__':
    raise SystemExit(export_site())
