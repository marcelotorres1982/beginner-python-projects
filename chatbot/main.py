import ollama

def chatbot():
    print("🤖 Chatbot LLaMA 3.1 iniciado! Digite 'sair' para encerrar.")

    while True:
        pergunta = input("Você: ")

        if pergunta.lower() == "sair":
            print("🤖 Até logo!")
            break

        resposta = ollama.chat(
            model="deepscaler:1.5b",
            messages=[
                {"role": "system", "content": "Você é um assistente útil."},
                {"role": "user", "content": pergunta}
            ]
                )

        print("🤖", resposta['message']['content'])

chatbot()
