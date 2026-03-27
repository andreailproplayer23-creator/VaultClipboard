import customtkinter as ctk
import threading
import time
import io
import base64
from PIL import Image as PILImage
from database import inizializza_db, salva_appunto, recupera_tutti, toggle_pin, elimina_item
from utils import VaultCrypto, get_clipboard_data, open_path, copy_to_system

class VaultClipboard(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Vault Clipboard Pro")
        self.geometry("600x800")
        self.crypto = VaultCrypto()
        self.internal_copy = False # Per non salvare quello che copiamo noi
        
        inizializza_db()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self.update_list)
        self.entry = ctk.CTkEntry(self, placeholder_text="Cerca nel sistema...", textvariable=self.search_var, height=50)
        self.entry.grid(row=0, column=0, padx=20, pady=20, sticky="ew")

        self.scroll_frame = ctk.CTkScrollableFrame(self, label_text="Cronologia Universale")
        self.scroll_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")

        threading.Thread(target=self.monitor, daemon=True).start()
        self.update_list()

    def monitor(self):
        last_data = ""
        while True:
            # Se stiamo copiando noi, aspettiamo che finisca
            if not self.internal_copy:
                data, tipo = get_clipboard_data()
                if data and str(data) != last_data:
                    enc = self.crypto.encrypt(str(data))
                    salva_appunto(enc, tipo)
                    last_data = str(data)
                    self.after(0, self.update_list)
            time.sleep(0.5)

    def execute_copy(self, text, tipo):
        self.internal_copy = True
        # Feedback visivo sul tasto per capire se il click è registrato
        print(f"Tentativo di copia: {tipo}") 
        success = copy_to_system(text, tipo)
        
        if success:
            # Feedback visivo temporaneo (opzionale)
            self.title("Vault - Copiato!")
            self.after(1000, lambda: self.title("Vault Clipboard Pro"))
        
        time.sleep(0.3)
        self.internal_copy = False

    def update_list(self, *args):
        for w in self.scroll_frame.winfo_children(): w.destroy()
        query = self.search_var.get().lower()
        for id_db, enc_text, tipo, pinned in recupera_tutti():
            text = self.crypto.decrypt(enc_text)
            if query in text.lower() or tipo == "image":
                self.add_item_ui(id_db, text, tipo, pinned)

    def add_item_ui(self, id_db, text, tipo, pinned):
        frame = ctk.CTkFrame(self.scroll_frame, fg_color="#2b2b2b" if not pinned else "#3d3d2d")
        frame.pack(fill="x", pady=5, padx=5)

        if tipo == "image":
            try:
                img_data = base64.b64decode(text)
                img = PILImage.open(io.BytesIO(img_data))
                img.thumbnail((120, 120))
                ctk_img = ctk.CTkImage(light_image=img, size=(100, 100))
                lbl = ctk.CTkLabel(frame, image=ctk_img, text="")
                lbl.pack(side="left", padx=10, pady=10)
            except: pass
        else:
            icon = {"file": "📄", "folder": "📂", "link": "🔗", "text": "📝"}.get(tipo, "📎")
            short_text = (text[:45] + '...') if len(text) > 45 else text
            lbl = ctk.CTkLabel(frame, text=f"{icon} {short_text}", anchor="w", font=("Segoe UI", 12))
            lbl.pack(side="left", padx=10, pady=15, expand=True, fill="x")

        # Pulsanti d'azione laterali
        ctk.CTkButton(frame, text="🗑️", width=35, fg_color="#631a1a", hover_color="#a82b2b", command=lambda: self.do_del(id_db)).pack(side="right", padx=5)
        ctk.CTkButton(frame, text="📌", width=35, fg_color="gold" if pinned else "gray", text_color="black" if pinned else "white", command=lambda: self.do_pin(id_db)).pack(side="right", padx=5)
        
        # TASTO COPIA - ORA ESEGUE L'INIEZIONE DI SISTEMA
        btn_copy = ctk.CTkButton(frame, text="Copia", width=65, command=lambda t=text, tp=tipo: self.execute_copy(t, tp))
        btn_copy.pack(side="right", padx=5)
        
        if tipo in ["file", "folder", "link"]:
            ctk.CTkButton(frame, text="Apri", width=65, fg_color="#1a631a", hover_color="#2b8a2b", command=lambda: open_path(text)).pack(side="right", padx=5)

    def do_pin(self, i): toggle_pin(i); self.update_list()
    def do_del(self, i): elimina_item(i); self.update_list()

if __name__ == "__main__":
    app = VaultClipboard()
    app.mainloop()