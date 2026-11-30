# -*- coding: utf-8 -*-
"""
Mega Burger - Versao visual Dark Red & Gold
Aplicativo desktop Windows com Tkinter e SQLite.
Dados salvos localmente no banco de dados do Mega Burger.
"""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
from pathlib import Path
import tempfile
import webbrowser
import html

APP_DIR = Path.home() / "SerafimPedidos"
APP_DIR.mkdir(exist_ok=True)
DB_PATH = APP_DIR / "serafim_pedidos.db"

BG = "#080808"
PANEL = "#151515"
PANEL2 = "#252525"
BLUE = "#d71920"       # vermelho principal
TEXT = "#fff8ed"
MUTED = "#b8aaa0"
GREEN = "#20a84a"
RED = "#d71920"
GOLD = "#f5bd28"

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          price REAL NOT NULL DEFAULT 0, stock INTEGER NOT NULL DEFAULT 0,
          supplier TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS suppliers(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          phone TEXT DEFAULT '', notes TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS orders(
          id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT NOT NULL,
          total REAL NOT NULL, status TEXT NOT NULL DEFAULT 'Pendente',
          created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS order_items(
          id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER,
          product_id INTEGER, product_name TEXT, qty INTEGER, price REAL);
        CREATE TABLE IF NOT EXISTS finance(
          id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
          description TEXT NOT NULL, amount REAL NOT NULL, created_at TEXT NOT NULL);
        """)

def money(v):
    return ("R$ {:,.2f}".format(float(v or 0))).replace(",", "X").replace(".", ",").replace("X", ".")

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Mega Burger - Sistema de Pedidos")
        self.geometry("1280x800")
        self.minsize(980, 650)
        self.configure(bg=BG)
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TNotebook", background=BG, borderwidth=0)
        self.style.configure("TNotebook.Tab", background=PANEL2, foreground=TEXT,
                             padding=(16, 10), font=("Segoe UI", 10, "bold"))
        self.style.map("TNotebook.Tab", background=[("selected", BLUE)])
        self.style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                             foreground=TEXT, rowheight=29, borderwidth=0)
        self.style.configure("Treeview.Heading", background=PANEL2, foreground=TEXT,
                             font=("Segoe UI", 9, "bold"), relief="flat")
        self.style.map("Treeview", background=[("selected", BLUE)])
        self.style.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2,
                             foreground=TEXT, arrowsize=14)
        self._build()
        self.refresh_all()

    def _build(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=22, pady=(18, 10))
        tk.Label(top, text="🍔 MEGA BURGER", bg=BG, fg=GOLD,
                 font=("Segoe UI", 27, "bold")).pack(anchor="w")
        tk.Label(top, text="SABOR QUE CONQUISTA!   •   PEDIDOS  •   ESTOQUE  •   FINANCEIRO",
                 bg=BG, fg=BLUE, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(2, 0))
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=12)
        self.tab_products = tk.Frame(self.tabs, bg=BG)
        self.tab_suppliers = tk.Frame(self.tabs, bg=BG)
        self.tab_orders = tk.Frame(self.tabs, bg=BG)
        self.tab_delivery = tk.Frame(self.tabs, bg=BG)
        self.tab_finance = tk.Frame(self.tabs, bg=BG)
        self.tab_reports = tk.Frame(self.tabs, bg=BG)
        for frame, title in [
            (self.tab_orders, "Pedidos"), (self.tab_products, "Estoque"),
            (self.tab_suppliers, "Fornecedores"), (self.tab_finance, "Financeiro"),
            (self.tab_delivery, "Entregas"), (self.tab_reports, "Relatórios")]:
            self.tabs.add(frame, text=title)
        self.build_products()
        self.build_suppliers()
        self.build_orders()
        self.build_delivery()
        self.build_finance()
        self.build_reports()

    def heading(self, parent, title, subtitle=""):
        tk.Label(parent, text=title, bg=BG, fg=TEXT,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=14, pady=(14, 2))
        if subtitle:
            tk.Label(parent, text=subtitle, bg=BG, fg=MUTED,
                     font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(0, 10))

    def button(self, parent, label, command, color=BLUE):
        return tk.Button(parent, text=label, command=command, bg=color, fg="white",
                         activebackground=color, activeforeground="white",
                         relief="flat", padx=14, pady=8,
                         font=("Segoe UI", 9, "bold"), cursor="hand2")

    def tree(self, parent, columns, headings, widths=None):
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="both", expand=True, padx=14, pady=10)
        t = ttk.Treeview(wrap, columns=columns, show="headings")
        for i, (col, head) in enumerate(zip(columns, headings)):
            t.heading(col, text=head)
            t.column(col, width=(widths[i] if widths else 130), anchor="w")
        sy = ttk.Scrollbar(wrap, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=sy.set)
        t.pack(side="left", fill="both", expand=True)
        sy.pack(side="right", fill="y")
        return t

    def build_products(self):
        self.heading(self.tab_products, "Controle de estoque", "Cadastre produtos e acompanhe quantidades disponíveis.")
        bar = tk.Frame(self.tab_products, bg=BG); bar.pack(fill="x", padx=14)
        self.button(bar, "+ Novo produto", self.add_product).pack(side="left", padx=(0, 8))
        self.button(bar, "＋ Entrada de estoque", self.stock_in, GOLD).pack(side="left")
        self.products_tree = self.tree(self.tab_products, ("id","name","price","stock","supplier"),
                                       ("Código","Produto","Preço","Estoque","Fornecedor"),
                                       (65,300,130,100,220))

    def build_suppliers(self):
        self.heading(self.tab_suppliers, "Cadastro de fornecedores", "Guarde os contatos dos seus fornecedores.")
        bar = tk.Frame(self.tab_suppliers, bg=BG); bar.pack(fill="x", padx=14)
        self.button(bar, "+ Novo fornecedor", self.add_supplier).pack(side="left")
        self.suppliers_tree = self.tree(self.tab_suppliers, ("id","name","phone","notes"),
                                        ("Código","Fornecedor","Telefone","Observações"),
                                        (65,250,180,400))

    def build_orders(self):
        self.heading(self.tab_orders, "Pedidos e vendas", "Ao registrar um pedido, o estoque é baixado automaticamente.")
        form = tk.Frame(self.tab_orders, bg=PANEL, padx=12, pady=12)
        form.pack(fill="x", padx=14, pady=4)
        self.customer_var = tk.StringVar()
        self.product_var = tk.StringVar()
        self.qty_var = tk.StringVar(value="1")
        tk.Label(form, text="Cliente", bg=PANEL, fg=TEXT).grid(row=0,column=0,sticky="w")
        tk.Entry(form, textvariable=self.customer_var, width=24, bg=PANEL2, fg=TEXT,
                 insertbackground=TEXT, relief="flat").grid(row=1,column=0,padx=(0,10),ipady=7)
        tk.Label(form, text="Produto", bg=PANEL, fg=TEXT).grid(row=0,column=1,sticky="w")
        self.product_combo = ttk.Combobox(form, textvariable=self.product_var, width=30, state="readonly")
        self.product_combo.grid(row=1,column=1,padx=(0,10),ipady=5)
        tk.Label(form, text="Quantidade", bg=PANEL, fg=TEXT).grid(row=0,column=2,sticky="w")
        tk.Entry(form, textvariable=self.qty_var, width=10, bg=PANEL2, fg=TEXT,
                 insertbackground=TEXT, relief="flat").grid(row=1,column=2,padx=(0,10),ipady=7)
        self.button(form, "Registrar pedido", self.create_order).grid(row=1,column=3)
        bar = tk.Frame(self.tab_orders, bg=BG); bar.pack(fill="x", padx=14, pady=6)
        self.button(bar, "Imprimir pedido selecionado", self.print_order).pack(side="left")
        self.orders_tree = self.tree(self.tab_orders, ("id","customer","total","status","date"),
                                     ("Pedido","Cliente","Total","Situação","Data"),
                                     (75,240,130,150,190))

    def build_delivery(self):
        self.heading(self.tab_delivery, "Controle de entregas", "Selecione um pedido e atualize o andamento da entrega.")
        bar = tk.Frame(self.tab_delivery, bg=BG); bar.pack(fill="x", padx=14)
        self.delivery_status = tk.StringVar(value="Em preparação")
        ttk.Combobox(bar, textvariable=self.delivery_status, state="readonly",
                     values=["Pendente","Em preparação","Saiu para entrega","Entregue","Cancelado"],
                     width=24).pack(side="left", padx=(0,8), ipady=5)
        self.button(bar, "Atualizar situação", self.update_delivery).pack(side="left")
        self.delivery_tree = self.tree(self.tab_delivery, ("id","customer","total","status","date"),
                                       ("Pedido","Cliente","Total","Situação","Data"),
                                       (75,240,130,180,190))

    def build_finance(self):
        self.heading(self.tab_finance, "Financeiro", "Registre despesas e acompanhe entradas e saídas.")
        bar = tk.Frame(self.tab_finance, bg=BG); bar.pack(fill="x", padx=14)
        self.button(bar, "+ Registrar despesa", self.add_expense, RED).pack(side="left", padx=(0,8))
        self.finance_summary = tk.Label(bar, text="", bg=BG, fg=GOLD,
                                         font=("Segoe UI", 11, "bold"))
        self.finance_summary.pack(side="left", padx=12)
        self.finance_tree = self.tree(self.tab_finance, ("id","kind","description","amount","date"),
                                      ("Código","Tipo","Descrição","Valor","Data"),
                                      (65,100,350,130,190))

    def build_reports(self):
        self.heading(self.tab_reports, "Relatórios de vendas", "Resumo geral dos pedidos registrados no sistema.")
        self.report_box = tk.Frame(self.tab_reports, bg=PANEL, padx=22, pady=22)
        self.report_box.pack(fill="x", padx=14, pady=14)
        self.report_label = tk.Label(self.report_box, text="", bg=PANEL, fg=TEXT,
                                     justify="left", font=("Segoe UI", 13), pady=8)
        self.report_label.pack(anchor="w")
        self.button(self.tab_reports, "Atualizar relatório", self.refresh_reports).pack(anchor="w", padx=14)

    def ask(self, title, fields):
        win = tk.Toplevel(self); win.title(title); win.configure(bg=PANEL)
        win.resizable(False, False); win.transient(self); win.grab_set()
        entries = {}
        for r, (label, default) in enumerate(fields):
            tk.Label(win, text=label, bg=PANEL, fg=TEXT).grid(row=r,column=0,sticky="w",padx=14,pady=7)
            e = tk.Entry(win, width=34, bg=PANEL2, fg=TEXT, insertbackground=TEXT, relief="flat")
            e.insert(0, default); e.grid(row=r,column=1,padx=14,pady=7,ipady=6)
            entries[label] = e
        result = {}
        def save():
            result.update({k:v.get().strip() for k,v in entries.items()})
            win.destroy()
        self.button(win, "Salvar", save).grid(row=len(fields),column=1,sticky="e",padx=14,pady=14)
        win.wait_window()
        return result if result else None

    def add_product(self):
        d = self.ask("Novo produto", [("Nome",""),("Preço de venda","0,00"),("Estoque inicial","0"),("Fornecedor","")])
        if not d: return
        try:
            price = float(d["Preço de venda"].replace(".","").replace(",","."))
            stock = int(d["Estoque inicial"])
            if not d["Nome"] or price < 0 or stock < 0: raise ValueError()
            with db() as c:
                c.execute("INSERT INTO products(name,price,stock,supplier) VALUES(?,?,?,?)",
                          (d["Nome"],price,stock,d["Fornecedor"]))
            self.refresh_all()
        except ValueError:
            messagebox.showerror("Dados inválidos","Informe nome, preço e estoque válidos.")

    def stock_in(self):
        sel = self.products_tree.selection()
        if not sel: return messagebox.showinfo("Estoque","Selecione um produto.")
        pid = self.products_tree.item(sel[0])["values"][0]
        q = simpledialog.askinteger("Entrada de estoque","Quantas unidades deseja adicionar?",minvalue=1,parent=self)
        if q:
            with db() as c: c.execute("UPDATE products SET stock=stock+? WHERE id=?",(q,pid))
            self.refresh_all()

    def add_supplier(self):
        d = self.ask("Novo fornecedor", [("Nome",""),("Telefone",""),("Observações","")])
        if not d: return
        if not d["Nome"]: return messagebox.showerror("Atenção","Informe o nome do fornecedor.")
        with db() as c:
            c.execute("INSERT INTO suppliers(name,phone,notes) VALUES(?,?,?)",
                      (d["Nome"],d["Telefone"],d["Observações"]))
        self.refresh_all()

    def create_order(self):
        customer = self.customer_var.get().strip()
        choice = self.product_var.get()
        try: qty = int(self.qty_var.get())
        except ValueError: qty = 0
        if not customer or not choice or qty < 1:
            return messagebox.showerror("Pedido","Informe cliente, produto e quantidade válida.")
        pid = int(choice.split(" - ",1)[0])
        with db() as c:
            p = c.execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone()
            if not p: return messagebox.showerror("Produto","Produto não encontrado.")
            if p["stock"] < qty:
                return messagebox.showerror("Estoque insuficiente",f"Disponível: {p['stock']} unidade(s).")
            total = p["price"] * qty
            now = datetime.now().strftime("%d/%m/%Y %H:%M")
            cur = c.execute("INSERT INTO orders(customer,total,status,created_at) VALUES(?,?,?,?)",
                            (customer,total,"Pendente",now))
            oid = cur.lastrowid
            c.execute("INSERT INTO order_items(order_id,product_id,product_name,qty,price) VALUES(?,?,?,?,?)",
                      (oid,pid,p["name"],qty,p["price"]))
            c.execute("UPDATE products SET stock=stock-? WHERE id=?",(qty,pid))
            c.execute("INSERT INTO finance(kind,description,amount,created_at) VALUES(?,?,?,?)",
                      ("Entrada",f"Venda do pedido #{oid}",total,now))
        self.customer_var.set(""); self.qty_var.set("1")
        self.refresh_all()
        messagebox.showinfo("Pedido registrado",f"Pedido #{oid} registrado com sucesso.")

    def selected_order_id(self, tree):
        sel = tree.selection()
        if not sel:
            messagebox.showinfo("Selecione","Selecione um pedido na lista.")
            return None
        return int(tree.item(sel[0])["values"][0])

    def update_delivery(self):
        oid = self.selected_order_id(self.delivery_tree)
        if oid is None: return
        status = self.delivery_status.get()
        with db() as c:
            c.execute("UPDATE orders SET status=? WHERE id=?",(status,oid))
        self.refresh_all()

    def print_order(self):
        oid = self.selected_order_id(self.orders_tree)
        if oid is None: return
        with db() as c:
            o = c.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
            items = c.execute("SELECT * FROM order_items WHERE order_id=?",(oid,)).fetchall()
        rows = "".join(f"<tr><td>{html.escape(x['product_name'])}</td><td>{x['qty']}</td><td>{money(x['price'])}</td><td>{money(x['qty']*x['price'])}</td></tr>" for x in items)
        page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Pedido {oid}</title>
        <style>body{{font:15px Arial;margin:40px;color:#222}}h1{{color:#d71920}}table{{width:100%;border-collapse:collapse;margin-top:25px}}td,th{{border:1px solid #bbb;padding:10px;text-align:left}}.total{{text-align:right;font-size:22px;margin-top:25px}}</style></head>
        <body><h1>MEGA BURGER</h1><h2>Comprovante do pedido #{oid}</h2>
        <p><b>Cliente:</b> {html.escape(o['customer'])}<br><b>Data:</b> {html.escape(o['created_at'])}<br><b>Situação:</b> {html.escape(o['status'])}</p>
        <table><tr><th>Produto</th><th>Qtd.</th><th>Preço</th><th>Subtotal</th></tr>{rows}</table>
        <p class="total"><b>Total: {money(o['total'])}</b></p><p>Obrigado pela preferência!</p>
        <script>window.onload=function(){{window.print();}}</script></body></html>"""
        path = APP_DIR / f"pedido_{oid}.html"
        path.write_text(page, encoding="utf-8")
        webbrowser.open(path.as_uri())

    def add_expense(self):
        d = self.ask("Registrar despesa", [("Descrição",""),("Valor","0,00")])
        if not d: return
        try:
            amount = float(d["Valor"].replace(".","").replace(",","."))
            if not d["Descrição"] or amount <= 0: raise ValueError()
            now = datetime.now().strftime("%d/%m/%Y %H:%M")
            with db() as c:
                c.execute("INSERT INTO finance(kind,description,amount,created_at) VALUES(?,?,?,?)",
                          ("Saída",d["Descrição"],amount,now))
            self.refresh_all()
        except ValueError:
            messagebox.showerror("Dados inválidos","Informe uma descrição e um valor maior que zero.")

    def refresh_all(self):
        self.refresh_products(); self.refresh_suppliers(); self.refresh_orders()
        self.refresh_finance(); self.refresh_reports()

    def fill_tree(self, tree, rows):
        for item in tree.get_children(): tree.delete(item)
        for row in rows: tree.insert("", "end", values=row)

    def refresh_products(self):
        with db() as c:
            rows = c.execute("SELECT id,name,price,stock,supplier FROM products ORDER BY name").fetchall()
        self.fill_tree(self.products_tree, [(r["id"],r["name"],money(r["price"]),r["stock"],r["supplier"]) for r in rows])
        self.product_combo["values"] = [f"{r['id']} - {r['name']} (Estoque: {r['stock']})" for r in rows if r["stock"] > 0]
        if self.product_combo["values"] and self.product_var.get() not in self.product_combo["values"]:
            self.product_var.set(self.product_combo["values"][0])
        elif not self.product_combo["values"]:
            self.product_var.set("")

    def refresh_suppliers(self):
        with db() as c: rows = c.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
        self.fill_tree(self.suppliers_tree, [(r["id"],r["name"],r["phone"],r["notes"]) for r in rows])

    def refresh_orders(self):
        with db() as c: rows = c.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        data = [(r["id"],r["customer"],money(r["total"]),r["status"],r["created_at"]) for r in rows]
        self.fill_tree(self.orders_tree,data); self.fill_tree(self.delivery_tree,data)

    def refresh_finance(self):
        with db() as c:
            rows = c.execute("SELECT * FROM finance ORDER BY id DESC").fetchall()
            incoming = c.execute("SELECT COALESCE(SUM(amount),0) FROM finance WHERE kind='Entrada'").fetchone()[0]
            outgoing = c.execute("SELECT COALESCE(SUM(amount),0) FROM finance WHERE kind='Saída'").fetchone()[0]
        self.fill_tree(self.finance_tree, [(r["id"],r["kind"],r["description"],money(r["amount"]),r["created_at"]) for r in rows])
        self.finance_summary.config(text=f"Entradas: {money(incoming)}    Despesas: {money(outgoing)}    Saldo: {money(incoming-outgoing)}")

    def refresh_reports(self):
        with db() as c:
            count = c.execute("SELECT COUNT(*) FROM orders WHERE status!='Cancelado'").fetchone()[0]
            total = c.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE status!='Cancelado'").fetchone()[0]
            pending = c.execute("SELECT COUNT(*) FROM orders WHERE status='Pendente'").fetchone()[0]
            delivered = c.execute("SELECT COUNT(*) FROM orders WHERE status='Entregue'").fetchone()[0]
            stock = c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            low = c.execute("SELECT COUNT(*) FROM products WHERE stock<=5").fetchone()[0]
        self.report_label.config(text=(
            f"PEDIDOS REGISTRADOS:  {count}\n\n"
            f"TOTAL DE VENDAS:  {money(total)}\n\n"
            f"PEDIDOS PENDENTES:  {pending}\n\n"
            f"ENTREGAS CONCLUÍDAS:  {delivered}\n\n"
            f"PRODUTOS CADASTRADOS:  {stock}\n\n"
            f"PRODUTOS COM ESTOQUE BAIXO (5 ou menos):  {low}"
        ))

if __name__ == "__main__":
    init_db()
    App().mainloop()
