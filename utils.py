import os
import base64
import subprocess
import uuid
import win32clipboard
import win32con
import time
import struct
import ctypes
from io import BytesIO
from PIL import Image, ImageGrab
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Struttura per far capire a Windows che stiamo copiando un FILE reale
class DROPFILES(ctypes.Structure):
    _fields_ = [("pFiles", ctypes.c_uint32),
                ("pt", ctypes.c_int * 2),
                ("fNC", ctypes.c_int),
                ("fWide", ctypes.c_int)]

class VaultCrypto:
    def __init__(self):
        self.key = self._generate_key()
        self.fernet = Fernet(self.key)

    def _generate_key(self):
        machine_id = str(uuid.getnode()).encode()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'vault_clipboard_secure',
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(machine_id))

    def encrypt(self, text):
        return self.fernet.encrypt(text.encode()).decode() if text else ""

    def decrypt(self, encrypted_text):
        try:
            return self.fernet.decrypt(encrypted_text.encode()).decode()
        except:
            return ""

def get_clipboard_data():
    try:
        win32clipboard.OpenClipboard(0)
        if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_HDROP):
            files = win32clipboard.GetClipboardData(win32clipboard.CF_HDROP)
            win32clipboard.CloseClipboard()
            if files:
                path = files[0]
                return path, ("file" if os.path.isfile(path) else "folder")
        if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_DIB):
            win32clipboard.CloseClipboard()
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                buffered = BytesIO()
                img.save(buffered, format="PNG")
                return base64.b64encode(buffered.getvalue()).decode(), "image"
        if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
            text = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
            return text, ("link" if text.startswith(("http", "www")) else "text")
        win32clipboard.CloseClipboard()
    except:
        try: win32clipboard.CloseClipboard()
        except: pass
    return None, None

def copy_to_system(data, tipo):
    """Copia avanzata con gestione memoria sicura per evitare Access Violation."""
    try:
        win32clipboard.OpenClipboard(0)
        win32clipboard.EmptyClipboard()

        if tipo in ["file", "folder"]:
            # Usiamo un approccio più "Pythonico" e sicuro per CF_HDROP
            # Creiamo la struttura DROPFILES con byte nudi per evitare puntatori nulli
            # pFiles (4 bytes), pt (8 bytes), fNC (4 bytes), fWide (4 bytes) = 20 bytes offset
            offset = 20 
            path_bytes = (data + '\0\0').encode('utf-16-le') # Doppia terminazione nulla per i file
            full_data = struct.pack('IiiII', offset, 0, 0, 0, 1) + path_bytes
            
            win32clipboard.SetClipboardData(win32con.CF_HDROP, full_data)
            # Mettiamo anche il testo come fallback
            win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, data)
            
        elif tipo == "image":
            img_data = base64.b64decode(data)
            img = Image.open(BytesIO(img_data))
            output = BytesIO()
            img.convert("RGB").save(output, "BMP")
            data_bmp = output.getvalue()[14:]
            win32clipboard.SetClipboardData(win32con.CF_DIB, data_bmp)
        else:
            win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, str(data))

        win32clipboard.CloseClipboard()
        return True
    except Exception as e:
        print(f"Errore: {e}")
        try: win32clipboard.CloseClipboard()
        except: pass
    return False

def open_path(path):
    try:
        path = os.path.normpath(path)
        if path.startswith("http"):
            os.startfile(path)
        else:
            subprocess.Popen(f'explorer /select,"{path}"' if os.path.isfile(path) else f'explorer "{path}"')
    except: pass