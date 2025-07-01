#!/usr/bin/env python3

from cryptography.fernet import Fernet

def main():
    key = Fernet.generate_key()
    print("Store the following key somewhere safe. It is used to encrypt and decrypt the database.")
    print(key.decode())  # base64-encoded 32-byte key

if __name__ == "__main__":
    main()