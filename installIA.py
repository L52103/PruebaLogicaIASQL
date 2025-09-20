from gpt4all import GPT4All

# Esto descarga el modelo 
print("Probando modelo por defecto...")
model = GPT4All("mistral-7b-instruct-v0.1.Q4_0.gguf", device="cpu")
print("Modelo cargado")
