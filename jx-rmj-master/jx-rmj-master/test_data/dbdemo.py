import sqlite3

# 连接到 SQLite 数据库
# 数据库文件是 your_database.db
# 如果文件不存在，会自动在当前目录创建
conn = sqlite3.connect('data.db')

# 创建一个 Cursor
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(activate_table);")
rows = cursor.fetchall()
for row in rows:
    print(row)
# 关闭 Cursor
cursor.close()

# 关闭 Connection
conn.close()