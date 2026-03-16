import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'instance', 'app.db')

def add_summary_column():
    if not os.path.exists(db_path):
        print("Database not found.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check if column exists
        cursor.execute("PRAGMA table_info(document)")
        columns = [info[1] for info in cursor.fetchall()]
        
        if 'summary' not in columns:
            print("Adding summary column...")
            cursor.execute("ALTER TABLE document ADD COLUMN summary TEXT")
            conn.commit()
            print("Summary column added.")
        else:
            print("Summary column already exists.")

        # Check for is_active in user table
        cursor.execute("PRAGMA table_info(user)")
        user_columns = [info[1] for info in cursor.fetchall()]
        
        if 'is_active' not in user_columns:
            print("Adding is_active column to user...")
            cursor.execute("ALTER TABLE user ADD COLUMN is_active BOOLEAN DEFAULT 1")
            conn.commit()
            print("is_active column added.")
        else:
            print("is_active column already exists.")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    add_summary_column()