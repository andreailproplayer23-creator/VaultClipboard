import sqlite3

def inizializza_db():
    conn = sqlite3.connect('vault_history.db')
    cursor = conn.cursor()
    # Tabella potenziata con tipo, pin e timestamp
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clip_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            testo TEXT NOT NULL,
            tipo TEXT DEFAULT 'text',
            is_pinned INTEGER DEFAULT 0,
            data_ora DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def salva_appunto(testo_criptato, tipo='text'):
    conn = sqlite3.connect('vault_history.db')
    cursor = conn.cursor()
    # Evita duplicati identici consecutivi
    cursor.execute("SELECT testo FROM clip_data ORDER BY id DESC LIMIT 1")
    ultimo = cursor.fetchone()
    
    if ultimo is None or ultimo[0] != testo_criptato:
        cursor.execute("INSERT INTO clip_data (testo, tipo) VALUES (?, ?)", (testo_criptato, tipo))
        conn.commit()
    conn.close()

def toggle_pin(item_id):
    conn = sqlite3.connect('vault_history.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE clip_data SET is_pinned = 1 - is_pinned WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()

def elimina_item(item_id):
    conn = sqlite3.connect('vault_history.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM clip_data WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()

def recupera_tutti():
    conn = sqlite3.connect('vault_history.db')
    cursor = conn.cursor()
    # Pinned in alto, poi i più recenti
    cursor.execute("SELECT id, testo, tipo, is_pinned FROM clip_data ORDER BY is_pinned DESC, id DESC")
    risultati = cursor.fetchall()
    conn.close()
    return risultati