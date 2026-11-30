
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3

# BANCO DE DADOS
db = sqlite3.connect("serafim_pedidos.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    preco REAL NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    telefone TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente TEXT,
    produto TEXT,
    quantidade INTEGER,
    total REAL
)
""")

db.commit()

# JANELA PRINCIPAL
janela = tk.Tk()
janela.title("Serafim Pedidos")
janela.geometry("1000x650")
janela.minsize(800, 500)
janela.configure(bg="#101827")

# ESTILOS
style = ttk.Style()
style.theme_use("clam")
style.configure(
    "TNotebook",
    background="#101827",
    borderwidth=0
)
style.configure(
    "TNotebook.Tab",
    background="#263449",
    foreground="white",
    padding=12
)
style.map(
    "TNotebook.Tab",
    background=[("selected", "#0879D9")]
)

# CABEÇALHO
cabecalho = tk.Frame(janela, bg="#0879D9", height=85)
cabecalho.pack(fill="x")

tk.Label(
    cabecalho,
    text="SERAFIM PEDIDOS",
    font=("Arial", 23, "bold"),
    bg="#0879D9",
    fg="white"
).pack(pady=20)

abas = ttk.Notebook(janela)
abas.pack(fill="both", expand=True, padx=15, pady=15)

# FUNÇÕES
def atualizar(tabela, sql, tree):
    for item in tree.get_children():
        tree.delete(item)

    cursor.execute(sql)
    for linha in cursor.fetchall():
        tree.insert("", "end", values=linha)


def adicionar_produto():
    nome = entrada_produto.get().strip()

    try:
        preco = float(entrada_preco.get().replace(",", "."))
        if not nome or preco < 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Erro", "Informe nome e preço válidos.")
        return

    cursor.execute(
        "INSERT INTO produtos (nome, preco) VALUES (?, ?)",
        (nome, preco)
    )
    db.commit()

    entrada_produto.delete(0, "end")
    entrada_preco.delete(0, "end")
    atualizar_produtos()


def adicionar_cliente():
    nome = entrada_cliente.get().strip()
    telefone = entrada_telefone.get().strip()

    if not nome:
        messagebox.showerror("Erro", "Informe o nome do cliente.")
        return

    cursor.execute(
        "INSERT INTO clientes (nome, telefone) VALUES (?, ?)",
        (nome, telefone)
    )
    db.commit()

    entrada_cliente.delete(0, "end")
    entrada_telefone.delete(0, "end")
    atualizar_clientes()


def atualizar_produtos():
    atualizar(
        "produtos",
        "SELECT id, nome, preco FROM produtos ORDER BY id DESC",
        lista_produtos
    )


def atualizar_clientes():
    atualizar(
        "clientes",
        "SELECT id, nome, telefone FROM clientes ORDER BY id DESC",
        lista_clientes
    )


def atualizar_pedidos():
    atualizar(
        "pedidos",
        "SELECT id, cliente, produto, quantidade, total FROM pedidos ORDER BY id DESC",
        lista_pedidos
    )


def adicionar_pedido():
    cliente = combo_cliente.get()
    produto = combo_produto.get()

    try:
        quantidade = int(entrada_quantidade.get())
        if quantidade <= 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Erro", "Informe uma quantidade válida.")
        return

    if not cliente or not produto:
        messagebox.showerror("Erro", "Cadastre e selecione cliente e produto.")
        return

    cursor.execute(
        "SELECT preco FROM produtos WHERE nome = ?",
        (produto,)
    )
    resultado = cursor.fetchone()

    if not resultado:
        return

    total = resultado[0] * quantidade

    cursor.execute(
        """INSERT INTO pedidos
        (cliente, produto, quantidade, total)
        VALUES (?, ?, ?, ?)""",
        (cliente, produto, quantidade, total)
    )
    db.commit()

    entrada_quantidade.delete(0, "end")
    atualizar_pedidos()

    messagebox.showinfo(
        "Pedido registrado",
        f"Total do pedido: R$ {total:.2f}"
    )


# ABA PRODUTOS
aba_produtos = tk.Frame(abas, bg="#172438")
abas.add(aba_produtos, text="Produtos")

tk.Label(
    aba_produtos, text="CADASTRO DE PRODUTOS",
    font=("Arial", 16, "bold"),
    bg="#172438", fg="white"
).pack(pady=15)

entrada_produto = tk.Entry(aba_produtos, width=30)
entrada_produto.pack(pady=5)
entrada_produto.insert(0, "")

tk.Label(
    aba_produtos, text="Nome do produto",
    bg="#172438", fg="white"
).pack()

entrada_preco = tk.Entry(aba_produtos, width=30)
entrada_preco.pack(pady=5)

tk.Label(
    aba_produtos, text="Preço (R$)",
    bg="#172438", fg="white"
).pack()

tk.Button(
    aba_produtos, text="ADICIONAR PRODUTO",
    command=adicionar_produto,
    bg="#0879D9", fg="white",
    font=("Arial", 10, "bold"),
    padx=15, pady=8
).pack(pady=10)

lista_produtos = ttk.Treeview(
    aba_produtos,
    columns=("ID", "Nome", "Preço"),
    show="headings"
)

for coluna in ("ID", "Nome", "Preço"):
    lista_produtos.heading(coluna, text=coluna)

lista_produtos.pack(fill="both", expand=True, padx=15, pady=10)

# ABA CLIENTES
aba_clientes = tk.Frame(abas, bg="#172438")
abas.add(aba_clientes, text="Clientes")

tk.Label(
    aba_clientes, text="CADASTRO DE CLIENTES",
    font=("Arial", 16, "bold"),
    bg="#172438", fg="white"
).pack(pady=15)

tk.Label(
    aba_clientes, text="Nome do cliente",
    bg="#172438", fg="white"
).pack()

entrada_cliente = tk.Entry(aba_clientes, width=35)
entrada_cliente.pack(pady=5)

tk.Label(
    aba_clientes, text="Telefone",
    bg="#172438", fg="white"
).pack()

entrada_telefone = tk.Entry(aba_clientes, width=35)
entrada_telefone.pack(pady=5)

tk.Button(
    aba_clientes, text="ADICIONAR CLIENTE",
    command=adicionar_cliente,
    bg="#0879D9", fg="white",
    font=("Arial", 10, "bold"),
    padx=15, pady=8
).pack(pady=10)

lista_clientes = ttk.Treeview(
    aba_clientes,
    columns=("ID", "Nome", "Telefone"),
    show="headings"
)

for coluna in ("ID", "Nome", "Telefone"):
    lista_clientes.heading(coluna, text=coluna)

lista_clientes.pack(fill="both", expand=True, padx=15, pady=10)

# ABA PEDIDOS
aba_pedidos = tk.Frame(abas, bg="#172438")
abas.add(aba_pedidos, text="Pedidos")

tk.Label(
    aba_pedidos, text="REGISTRAR PEDIDO",
    font=("Arial", 16, "bold"),
    bg="#172438", fg="white"
).pack(pady=15)

tk.Label(
    aba_pedidos, text="Cliente",
    bg="#172438", fg="white"
).pack()

combo_cliente = ttk.Combobox(aba_pedidos, width=35)
combo_cliente.pack(pady=5)

tk.Label(
    aba_pedidos, text="Produto",
    bg="#172438", fg="white"
).pack()

combo_produto = ttk.Combobox(aba_pedidos, width=35)
combo_produto.pack(pady=5)

tk.Label(
    aba_pedidos, text="Quantidade",
    bg="#172438", fg="white"
).pack()

entrada_quantidade = tk.Entry(aba_pedidos, width=20)
entrada_quantidade.pack(pady=5)

def atualizar_selecoes():
    cursor.execute("SELECT nome FROM clientes ORDER BY nome")
    combo_cliente["values"] = [x[0] for x in cursor.fetchall()]

    cursor.execute("SELECT nome FROM produtos ORDER BY nome")
    combo_produto["values"] = [x[0] for x in cursor.fetchall()]

    atualizar_pedidos()

tk.Button(
    aba_pedidos, text="ATUALIZAR LISTAS",
    command=atualizar_selecoes,
    bg="#40536C", fg="white"
).pack(pady=5)

tk.Button(
    aba_pedidos, text="REGISTRAR PEDIDO",
    command=adicionar_pedido,
    bg="#0879D9", fg="white",
    font=("Arial", 10, "bold"),
    padx=15, pady=8
).pack(pady=10)

lista_pedidos = ttk.Treeview(
    aba_pedidos,
    columns=("ID", "Cliente", "Produto", "Quantidade", "Total"),
    show="headings"
)

for coluna in ("ID", "Cliente", "Produto", "Quantidade", "Total"):
    lista_pedidos.heading(coluna, text=coluna)

lista_pedidos.pack(fill="both", expand=True, padx=15, pady=10)

# INICIALIZAÇÃO
atualizar_produtos()
atualizar_clientes()
atualizar_pedidos()
atualizar_selecoes()

def fechar():
    db.close()
    janela.destroy()

janela.protocol("WM_DELETE_WINDOW", fechar)
janela.mainloop()
