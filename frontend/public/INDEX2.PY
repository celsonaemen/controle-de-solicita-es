from tkinter import *

janela = Tk() 

texto = Label(janela, text='ola juninho')
texto.pack(padx=100, pady=20)

botao_1 = Button(janela, text='Clique aqui')
botao_1.pack(padx=10, pady=20)

janela.geometry('400x400')

janela.title('Minha Janela')

janela.mainloop() 