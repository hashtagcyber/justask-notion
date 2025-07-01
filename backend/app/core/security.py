from cryptography.fernet import Fernet
import base64

class KeyEncryption:
    def __init__(self, secret_key: str):
        self.cipher = Fernet(secret_key)
    
    def encrypt(self, data: str) -> str:
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        return self.cipher.decrypt(encrypted_data.encode()).decode() 