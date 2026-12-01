# -*- coding: utf-8 -*-
"""MEGA BURGER - sistema desktop Tkinter + SQLite (Python 3.8+)."""
import os, sys, sqlite3, hashlib, secrets, tempfile, webbrowser, html
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog

APP_DIR = Path.home() / "MegaBurger"
APP_DIR.mkdir(exist_ok=True)
DB_PATH = APP_DIR / "mega_burger.db"
BG, PANEL, PANEL2 = "#080808", "#151515", "#242424"
RED, GOLD, GREEN, BLUE, PURPLE = "#d71920", "#f5bd28", "#20a84a", "#1769d2", "#8125b8"
WHITE, MUTED = "#fff8ed", "#b8aaa0"
STATUSES = ["Pendente", "Em preparação", "Saiu para entrega", "Entregue", "Cancelado"]

def now(): return datetime.now().strftime("%d/%m/%Y %H:%M")
def money(v): return ("R$ {:,.2f}".format(float(v or 0))).replace(",", "X").replace(".", ",").replace("X", ".")
def number(s): return float(str(s).replace("R$", "").replace(".", "").replace(",", ".").strip())
def db():
    c = sqlite3.connect(str(DB_PATH)); c.row_factory = sqlite3.Row; return c
def digest(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT DEFAULT '', price REAL NOT NULL DEFAULT 0, stock INTEGER NOT NULL DEFAULT 0, supplier TEXT DEFAULT '', description TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT DEFAULT '', notes TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS clients(id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT DEFAULT '', address TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, customer TEXT NOT NULL, phone TEXT DEFAULT '', address TEXT DEFAULT '', total REAL NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, notes TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY, order_id INTEGER, product_id INTEGER, product_name TEXT, qty INTEGER, price REAL);
        CREATE TABLE IF NOT EXISTS finance(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, category TEXT DEFAULT '', description TEXT NOT NULL, amount REAL NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, recovery TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS stock_log(id INTEGER PRIMARY KEY, product_id INTEGER, description TEXT, qty INTEGER, created_at TEXT);
        """)
        # Compatibilidade com banco criado por versões anteriores
        for table, col, decl in [("products","category","TEXT DEFAULT ''"),("products","description","TEXT DEFAULT ''"),("orders","phone","TEXT DEFAULT ''"),("orders","address","TEXT DEFAULT ''"),("orders","notes","TEXT DEFAULT ''"),("finance","category","TEXT DEFAULT ''")]:
            cols=[r[1] for r in c.execute("PRAGMA table_info("+table+")")]
            if col not in cols: c.execute("ALTER TABLE %s ADD COLUMN %s %s"%(table,col,decl))
        if not c.execute("SELECT id FROM users LIMIT 1").fetchone():
            c.execute("INSERT INTO users(username,password,recovery) VALUES(?,?,?)",("admin",digest("123456"),digest("12345678")))
        defaults={"restaurant":"Mega Burger", "address":"", "phone":"", "printer":"", "currency":"BRL"}
        for k,v in defaults.items(): c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",(k,v))

class Login(tk.Toplevel):
    def __init__(self, master):
        tk.Toplevel.__init__(self, master); self.master=master; self.ok=False
        self.title("Mega Burger - Login"); self.geometry("430x360"); self.configure(bg=BG); self.resizable(False,False)
        self.transient(master); self.grab_set()
        tk.Label(self,text="🍔 MEGA BURGER",bg=BG,fg=GOLD,font=("Segoe UI",25,"bold")).pack(pady=(24,4))
        tk.Label(self,text="ACESSE O SISTEMA",bg=BG,fg=WHITE,font=("Segoe UI",14,"bold")).pack(pady=5)
        box=tk.Frame(self,bg=PANEL,padx=22,pady=18); box.pack(fill="x",padx=25,pady=10)
        tk.Label(box,text="Usuário",bg=PANEL,fg=WHITE).pack(anchor="w")
        self.user=tk.Entry(box,bg=PANEL2,fg=WHITE,insertbackground=WHITE,relief="flat"); self.user.pack(fill="x",ipady=8,pady=(3,12)); self.user.insert(0,"admin")
        tk.Label(box,text="Senha",bg=PANEL,fg=WHITE).pack(anchor="w")
        self.pw=tk.Entry(box,show="•",bg=PANEL2,fg=WHITE,insertbackground=WHITE,relief="flat"); self.pw.pack(fill="x",ipady=8,pady=3); self.pw.bind("<Return>",lambda e:self.login())
        tk.Button(self,text="ENTRAR",command=self.login,bg=RED,fg="white",relief="flat",font=("Segoe UI",11,"bold"),padx=30,pady=9).pack(pady=9)
        tk.Button(self,text="Esqueci usuário/senha",command=self.recover,bg=PANEL2,fg=GOLD,relief="flat").pack()
        self.protocol("WM_DELETE_WINDOW",master.destroy)
    def login(self):
        with db() as c: u=c.execute("SELECT * FROM users WHERE username=? AND password=?",(self.user.get().strip(),digest(self.pw.get()))).fetchone()
        if u: self.ok=True; self.destroy()
        else: messagebox.showerror("Acesso negado","Usuário ou senha incorretos.",parent=self)
    def recover(self):
        code=simpledialog.askstring("Recuperação","Informe o código de recuperação:",show="*",parent=self)
        if not code:return
        with db() as c: u=c.execute("SELECT id FROM users WHERE recovery=?",(digest(code),)).fetchone()
        if not u: return messagebox.showerror("Recuperação","Código inválido.",parent=self)
        username=simpledialog.askstring("Recuperação","Novo usuário:",parent=self)
        password=simpledialog.askstring("Recuperação","Nova senha:",show="*",parent=self)
        if username and password:
            try:
                with db() as c:c.execute("UPDATE users SET username=?,password=? WHERE id=?",(username.strip(),digest(password),u["id"]))
                messagebox.showinfo("Recuperação","Acesso atualizado. Entre com os novos dados.",parent=self)
            except sqlite3.IntegrityError: messagebox.showerror("Erro","Esse usuário já existe.",parent=self)

class App(tk.Tk):
    def __init__(self):
        tk.Tk.__init__(self); self.withdraw(); init_db()
        self.title("Mega Burger - Sistema de Gestão"); self.geometry("1360x850"); self.minsize(1050,700); self.configure(bg=BG)
        self.style=ttk.Style(self); self.style.theme_use("clam")
        self.style.configure("TNotebook",background=BG,borderwidth=0); self.style.configure("TNotebook.Tab",background=PANEL2,foreground=WHITE,padding=(13,9),font=("Segoe UI",9,"bold")); self.style.map("TNotebook.Tab",background=[("selected",RED)])
        self.style.configure("Treeview",background=PANEL,fieldbackground=PANEL,foreground=WHITE,rowheight=27); self.style.configure("Treeview.Heading",background=PANEL2,foreground=GOLD,font=("Segoe UI",9,"bold")); self.style.map("Treeview",background=[("selected",RED)])
        self.style.configure("TCombobox",fieldbackground=PANEL2,background=PANEL2,foreground=WHITE)
        self.user_login="admin"; self._build(); self.refresh_all(); self.deiconify()
        dlg=Login(self); self.wait_window(dlg)
        if not dlg.ok:self.destroy(); return
        with db() as c:self.user_login=c.execute("SELECT username FROM users LIMIT 1").fetchone()[0]
        self.status_user.config(text="Olá, %s"%self.user_login)
    def btn(self,parent,text,cmd,color=RED): return tk.Button(parent,text=text,command=cmd,bg=color,fg="white",activebackground=color,activeforeground="white",relief="flat",padx=12,pady=7,font=("Segoe UI",9,"bold"),cursor="hand2")
    def label(self,p,text,size=10,color=WHITE,bg=None,bold=False):return tk.Label(p,text=text,bg=bg or p.cget("bg"),fg=color,font=("Segoe UI",size,"bold" if bold else "normal"))
    def _build(self):
        top=tk.Frame(self,bg=BG);top.pack(fill="x",padx=20,pady=(14,5))
        self.label(top,"🍔 MEGA BURGER",26,GOLD,BG,True).pack(side="left")
        self.status_user=self.label(top,"",10,WHITE,BG,True);self.status_user.pack(side="right",padx=12)
        self.label(self,"SABOR QUE CONQUISTA!   •   PEDIDOS  •   ESTOQUE  •   FINANCEIRO  •   RELATÓRIOS",9,RED,BG,True).pack(anchor="w",padx=23)
        self.tabs=ttk.Notebook(self);self.tabs.pack(fill="both",expand=True,padx=15,pady=12)
        self.pages={}
        for key,title in [("home","Início"),("orders","Pedidos"),("products","Estoque / Cardápio"),("clients","Clientes"),("suppliers","Fornecedores"),("finance","Financeiro"),("reports","Relatórios"),("delivery","Entregas"),("settings","Configurações"),("security","Segurança")]:
            f=tk.Frame(self.tabs,bg=BG);self.pages[key]=f;self.tabs.add(f,text=title)
        self.build_home();self.build_products();self.build_clients();self.build_suppliers();self.build_orders();self.build_finance();self.build_reports();self.build_delivery();self.build_settings();self.build_security()
    def heading(self,p,title,sub=""):
        self.label(p,title,17,WHITE,BG,True).pack(anchor="w",padx=14,pady=(14,2))
        if sub:self.label(p,sub,9,MUTED,BG).pack(anchor="w",padx=14,pady=(0,10))
    def tree(self,p,cols,heads,widths):
        wrap=tk.Frame(p,bg=BG);wrap.pack(fill="both",expand=True,padx=14,pady=10);t=ttk.Treeview(wrap,columns=cols,show="headings")
        for col,h,w in zip(cols,heads,widths):t.heading(col,text=h);t.column(col,width=w,anchor="w")
        sy=ttk.Scrollbar(wrap,orient="vertical",command=t.yview);sx=ttk.Scrollbar(wrap,orient="horizontal",command=t.xview);t.configure(yscrollcommand=sy.set,xscrollcommand=sx.set);t.pack(side="left",fill="both",expand=True);sy.pack(side="right",fill="y");sx.pack(side="bottom",fill="x");return t
    def bar(self,p):f=tk.Frame(p,bg=BG);f.pack(fill="x",padx=14,pady=4);return f
    def form(self,title,fields):
        w=tk.Toplevel(self);w.title(title);w.configure(bg=PANEL);w.resizable(False,False);w.transient(self);w.grab_set();entries={}
        for i,(key,val) in enumerate(fields):
            self.label(w,key,9,WHITE,PANEL).grid(row=i,column=0,sticky="w",padx=12,pady=6)
            e=tk.Entry(w,width=38,bg=PANEL2,fg=WHITE,insertbackground=WHITE,relief="flat");e.insert(0,str(val));e.grid(row=i,column=1,padx=12,pady=6,ipady=6);entries[key]=e
        result={}
        def save():result.update((k,e.get().strip()) for k,e in entries.items());w.destroy()
        self.btn(w,"Salvar",save).grid(row=len(fields),column=1,sticky="e",padx=12,pady=12);w.wait_window();return result or None
    def selected(self,t):
        s=t.selection()
        if not s:messagebox.showinfo("Seleção","Selecione um registro na lista.");return None
        return int(t.item(s[0])["values"][0])
    def fill(self,t,rows):
        for x in t.get_children():t.delete(x)
        for r in rows:t.insert("","end",values=r)
    def build_home(self):
        p=self.pages["home"];self.heading(p,"Painel principal","Resumo atualizado do movimento do estabelecimento.")
        self.home_summary=tk.Label(p,text="",bg=PANEL,fg=GOLD,font=("Segoe UI",17,"bold"),justify="left",padx=25,pady=25);self.home_summary.pack(fill="x",padx=15,pady=12)
        for key,text in [("orders","Novo pedido"),("products","Cadastrar produto"),("finance","Lançar despesa"),("reports","Ver relatórios")]:self.btn(p,text,lambda k=key:self.tabs.select(self.pages[k]),RED if key=="orders" else PANEL2).pack(side="left",padx=8,pady=10)
    def build_products(self):
        p=self.pages["products"];self.heading(p,"Produtos e estoque","Cadastre, edite, remova produtos e registre entradas de estoque.");b=self.bar(p)
        self.btn(b,"+ Novo produto",self.add_product).pack(side="left",padx=3);self.btn(b,"Editar",self.edit_product,PANEL2).pack(side="left",padx=3);self.btn(b,"Excluir",self.delete_product,PANEL2).pack(side="left",padx=3);self.btn(b,"Entrada de estoque",self.stock_in,GREEN).pack(side="left",padx=3)
        self.products_tree=self.tree(p,("id","name","category","price","stock","supplier"),("Código","Produto","Categoria","Preço","Estoque","Fornecedor"),(60,230,140,110,90,180))
    def product_data(self,old=None):return self.form("Produto",[("Nome",old["name"] if old else ""),("Categoria",old["category"] if old else "Hambúrgueres"),("Preço",str(old["price"]) if old else "0,00"),("Estoque",str(old["stock"]) if old else "0"),("Fornecedor",old["supplier"] if old else ""),("Descrição",old["description"] if old else "")])
    def add_product(self):
        d=self.product_data()
        if not d:return
        try:
            if not d["Nome"]:raise ValueError()
            with db() as c:c.execute("INSERT INTO products(name,category,price,stock,supplier,description) VALUES(?,?,?,?,?,?)",(d["Nome"],d["Categoria"],number(d["Preço"]),int(d["Estoque"]),d["Fornecedor"],d["Descrição"]))
            self.refresh_all()
        except Exception as e:messagebox.showerror("Produto","Confira preço e estoque. "+str(e))
    def edit_product(self):
        pid=self.selected(self.products_tree)
        if pid is None:return
        with db() as c:r=c.execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone()
        d=self.product_data(r)
        if d:
            try:
                with db() as c:c.execute("UPDATE products SET name=?,category=?,price=?,stock=?,supplier=?,description=? WHERE id=?",(d["Nome"],d["Categoria"],number(d["Preço"]),int(d["Estoque"]),d["Fornecedor"],d["Descrição"],pid))
                self.refresh_all()
            except Exception as e:messagebox.showerror("Erro",str(e))
    def delete_product(self):
        pid=self.selected(self.products_tree)
        if pid and messagebox.askyesno("Excluir","Excluir produto selecionado?"):
            with db() as c:c.execute("DELETE FROM products WHERE id=?",(pid,))
            self.refresh_all()
    def stock_in(self):
        pid=self.selected(self.products_tree)
        if pid is None:return
        q=simpledialog.askinteger("Entrada de estoque","Quantidade a adicionar:",minvalue=1,parent=self)
        if q:
            with db() as c:c.execute("UPDATE products SET stock=stock+? WHERE id=?",(q,pid));c.execute("INSERT INTO stock_log(product_id,description,qty,created_at) VALUES(?,?,?,?)",(pid,"Entrada manual",q,now()))
            self.refresh_all()
    def build_clients(self):
        p=self.pages["clients"];self.heading(p,"Cadastro de clientes","Mantenha nome, telefone e endereço dos clientes.");b=self.bar(p);self.btn(b,"+ Novo cliente",self.add_client).pack(side="left");self.btn(b,"Editar",self.edit_client,PANEL2).pack(side="left",padx=5);self.btn(b,"Excluir",self.delete_client,PANEL2).pack(side="left")
        self.clients_tree=self.tree(p,("id","name","phone","address"),("Código","Cliente","Telefone","Endereço"),(60,240,170,450))
    def client_form(self,r=None):return self.form("Cliente",[("Nome",r["name"] if r else ""),("Telefone",r["phone"] if r else ""),("Endereço",r["address"] if r else "")])
    def add_client(self):
        d=self.client_form()
        if d and d["Nome"]:
            with db() as c:c.execute("INSERT INTO clients(name,phone,address) VALUES(?,?,?)",(d["Nome"],d["Telefone"],d["Endereço"]))
            self.refresh_all()
    def edit_client(self):
        i=self.selected(self.clients_tree)
        if i is None:return
        with db() as c:r=c.execute("SELECT * FROM clients WHERE id=?",(i,)).fetchone()
        d=self.client_form(r)
        if d:
            with db() as c:c.execute("UPDATE clients SET name=?,phone=?,address=? WHERE id=?",(d["Nome"],d["Telefone"],d["Endereço"],i))
            self.refresh_all()
    def delete_client(self):
        i=self.selected(self.clients_tree)
        if i and messagebox.askyesno("Excluir","Excluir cliente?"):
            with db() as c:c.execute("DELETE FROM clients WHERE id=?",(i,))
            self.refresh_all()
    def build_suppliers(self):
        p=self.pages["suppliers"];self.heading(p,"Fornecedores","Cadastro e edição de contatos de fornecedores.");b=self.bar(p);self.btn(b,"+ Novo fornecedor",self.add_supplier).pack(side="left");self.btn(b,"Editar",self.edit_supplier,PANEL2).pack(side="left",padx=5);self.btn(b,"Excluir",self.delete_supplier,PANEL2).pack(side="left")
        self.suppliers_tree=self.tree(p,("id","name","phone","notes"),("Código","Fornecedor","Telefone","Observações"),(60,250,180,450))
    def supplier_form(self,r=None):return self.form("Fornecedor",[("Nome",r["name"] if r else ""),("Telefone",r["phone"] if r else ""),("Observações",r["notes"] if r else "")])
    def add_supplier(self):
        d=self.supplier_form()
        if d and d["Nome"]:
            with db() as c:c.execute("INSERT INTO suppliers(name,phone,notes) VALUES(?,?,?)",(d["Nome"],d["Telefone"],d["Observações"]))
            self.refresh_all()
    def edit_supplier(self):
        i=self.selected(self.suppliers_tree)
        if i is None:return
        with db() as c:r=c.execute("SELECT * FROM suppliers WHERE id=?",(i,)).fetchone()
        d=self.supplier_form(r)
        if d:
            with db() as c:c.execute("UPDATE suppliers SET name=?,phone=?,notes=? WHERE id=?",(d["Nome"],d["Telefone"],d["Observações"],i))
            self.refresh_all()
    def delete_supplier(self):
        i=self.selected(self.suppliers_tree)
        if i and messagebox.askyesno("Excluir","Excluir fornecedor?"):
            with db() as c:c.execute("DELETE FROM suppliers WHERE id=?",(i,))
            self.refresh_all()
    def build_orders(self):
        p=self.pages["orders"];self.heading(p,"Pedidos e vendas","Crie pedidos, altere situação, edite dados e imprima comprovantes.");form=tk.Frame(p,bg=PANEL,padx=12,pady=10);form.pack(fill="x",padx=14)
        self.customer=tk.StringVar();self.phone=tk.StringVar();self.address=tk.StringVar();self.product=tk.StringVar();self.qty=tk.StringVar(value="1")
        for col,(lab,var,w) in enumerate([("Cliente",self.customer,20),("Telefone",self.phone,15),("Endereço",self.address,25)]):
            self.label(form,lab,9,WHITE,PANEL).grid(row=0,column=col,sticky="w");tk.Entry(form,textvariable=var,width=w,bg=PANEL2,fg=WHITE,insertbackground=WHITE,relief="flat").grid(row=1,column=col,padx=4,ipady=6)
        self.label(form,"Produto",9,WHITE,PANEL).grid(row=0,column=3,sticky="w");self.product_combo=ttk.Combobox(form,textvariable=self.product,width=27,state="readonly");self.product_combo.grid(row=1,column=3,padx=4,ipady=4)
        self.label(form,"Qtd.",9,WHITE,PANEL).grid(row=0,column=4,sticky="w");tk.Entry(form,textvariable=self.qty,width=6,bg=PANEL2,fg=WHITE,insertbackground=WHITE,relief="flat").grid(row=1,column=4,padx=4,ipady=6)
        self.btn(form,"Registrar pedido",self.create_order).grid(row=1,column=5,padx=5)
        b=self.bar(p);self.btn(b,"Imprimir pedido",self.print_order).pack(side="left",padx=3);self.btn(b,"Editar cliente / situação",self.edit_order,PANEL2).pack(side="left",padx=3);self.btn(b,"Excluir pedido",self.delete_order,PANEL2).pack(side="left",padx=3)
        self.orders_tree=self.tree(p,("id","customer","phone","total","status","date"),("Nº","Cliente","Telefone","Total","Situação","Data"),(55,180,130,110,160,160))
    def create_order(self):
        try:
            q=int(self.qty.get());pid=int(self.product.get().split(" - ",1)[0]);customer=self.customer.get().strip()
            if not customer or q<1:raise ValueError()
            with db() as c:
                pr=c.execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone()
                if not pr or pr["stock"]<q:raise RuntimeError("Estoque insuficiente.")
                total=pr["price"]*q;cur=c.execute("INSERT INTO orders(customer,phone,address,total,status,created_at) VALUES(?,?,?,?,?,?)",(customer,self.phone.get(),self.address.get(),total,"Pendente",now()));oid=cur.lastrowid
                c.execute("INSERT INTO order_items(order_id,product_id,product_name,qty,price) VALUES(?,?,?,?,?)",(oid,pid,pr["name"],q,pr["price"]))
                c.execute("UPDATE products SET stock=stock-? WHERE id=?",(q,pid));c.execute("INSERT INTO finance(kind,category,description,amount,created_at) VALUES(?,?,?,?,?)",("Entrada","Venda", "Venda pedido #"+str(oid),total,now()))
            self.customer.set("");self.phone.set("");self.address.set("");self.qty.set("1");self.refresh_all();messagebox.showinfo("Pedido","Pedido #%s criado."%oid)
        except RuntimeError as e:messagebox.showerror("Pedido",str(e))
        except Exception:messagebox.showerror("Pedido","Preencha cliente, produto e quantidade corretamente.")
    def edit_order(self):
        oid=self.selected(self.orders_tree)
        if oid is None:return
        with db() as c:r=c.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
        d=self.form("Editar pedido #%s"%oid,[("Cliente",r["customer"]),("Telefone",r["phone"]),("Endereço",r["address"]),("Situação",r["status"]),("Observações",r["notes"])])
        if d:
            with db() as c:c.execute("UPDATE orders SET customer=?,phone=?,address=?,status=?,notes=? WHERE id=?",(d["Cliente"],d["Telefone"],d["Endereço"],d["Situação"],d["Observações"],oid))
            self.refresh_all()
    def delete_order(self):
        oid=self.selected(self.orders_tree)
        if oid is None or not messagebox.askyesno("Excluir pedido","Excluir o pedido? O estoque será devolvido e a venda será estornada."):return
        with db() as c:
            o=c.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone();items=c.execute("SELECT * FROM order_items WHERE order_id=?",(oid,)).fetchall()
            for x in items:
                if x["product_id"]:c.execute("UPDATE products SET stock=stock+? WHERE id=?",(x["qty"],x["product_id"]))
            c.execute("DELETE FROM order_items WHERE order_id=?",(oid,));c.execute("DELETE FROM orders WHERE id=?",(oid,));c.execute("INSERT INTO finance(kind,category,description,amount,created_at) VALUES(?,?,?,?,?)",("Saída","Estorno","Estorno pedido #"+str(oid),o["total"],now()))
        self.refresh_all()
    def build_finance(self):
        p=self.pages["finance"];self.heading(p,"Financeiro","Registre receitas e despesas; edite, exclua e imprima o demonstrativo.");b=self.bar(p)
        self.btn(b,"+ Nova entrada",lambda:self.add_finance("Entrada"),GREEN).pack(side="left",padx=3);self.btn(b,"+ Nova despesa",lambda:self.add_finance("Saída"),RED).pack(side="left",padx=3);self.btn(b,"Editar lançamento",self.edit_finance,PANEL2).pack(side="left",padx=3);self.btn(b,"Excluir lançamento",self.delete_finance,PANEL2).pack(side="left",padx=3);self.btn(b,"Imprimir financeiro",self.print_finance,BLUE).pack(side="left",padx=3)
        self.finance_summary=self.label(p,"",12,GOLD,BG,True);self.finance_summary.pack(anchor="w",padx=16,pady=8)
        self.finance_tree=self.tree(p,("id","kind","category","description","amount","date"),("Código","Tipo","Categoria","Descrição","Valor","Data"),(60,90,130,300,110,160))
    def finance_form(self,kind,r=None):return self.form("Lançamento financeiro",[("Tipo",kind),("Categoria",r["category"] if r else "Geral"),("Descrição",r["description"] if r else ""),("Valor",str(r["amount"]) if r else "0,00")])
    def add_finance(self,kind):
        d=self.finance_form(kind)
        if d:
            try:
                with db() as c:c.execute("INSERT INTO finance(kind,category,description,amount,created_at) VALUES(?,?,?,?,?)",(d["Tipo"],d["Categoria"],d["Descrição"],number(d["Valor"]),now()))
                self.refresh_all()
            except Exception as e:messagebox.showerror("Financeiro",str(e))
    def edit_finance(self):
        i=self.selected(self.finance_tree)
        if i is None:return
        with db() as c:r=c.execute("SELECT * FROM finance WHERE id=?",(i,)).fetchone()
        d=self.finance_form(r["kind"],r)
        if d:
            try:
                with db() as c:c.execute("UPDATE finance SET kind=?,category=?,description=?,amount=? WHERE id=?",(d["Tipo"],d["Categoria"],d["Descrição"],number(d["Valor"]),i))
                self.refresh_all()
            except Exception as e:messagebox.showerror("Financeiro",str(e))
    def delete_finance(self):
        i=self.selected(self.finance_tree)
        if i and messagebox.askyesno("Excluir","Excluir lançamento financeiro selecionado?"):
            with db() as c:c.execute("DELETE FROM finance WHERE id=?",(i,))
            self.refresh_all()
    def build_reports(self):
        p=self.pages["reports"];self.heading(p,"Relatórios gerenciais","Consulte o resumo de vendas, despesas, lucro, pedidos e estoque.");b=self.bar(p);self.btn(b,"Atualizar",self.refresh_reports,PANEL2).pack(side="left",padx=3);self.btn(b,"Imprimir relatório",self.print_report,BLUE).pack(side="left",padx=3);self.btn(b,"Imprimir financeiro",self.print_finance,GREEN).pack(side="left",padx=3)
        self.report_label=tk.Label(p,text="",bg=PANEL,fg=WHITE,font=("Segoe UI",14),justify="left",anchor="nw",padx=25,pady=20);self.report_label.pack(fill="both",expand=True,padx=14,pady=10)
    def build_delivery(self):
        p=self.pages["delivery"];self.heading(p,"Controle de entregas","Atualize o andamento dos pedidos.");b=self.bar(p);self.delivery_status=tk.StringVar(value=STATUSES[1]);ttk.Combobox(b,textvariable=self.delivery_status,values=STATUSES,state="readonly",width=22).pack(side="left",padx=5);self.btn(b,"Atualizar situação",self.update_delivery).pack(side="left")
        self.delivery_tree=self.tree(p,("id","customer","phone","total","status","date"),("Nº","Cliente","Telefone","Total","Situação","Data"),(55,180,130,110,160,160))
    def update_delivery(self):
        i=self.selected(self.delivery_tree)
        if i:
            with db() as c:c.execute("UPDATE orders SET status=? WHERE id=?",(self.delivery_status.get(),i))
            self.refresh_all()
    def build_settings(self):
        p=self.pages["settings"];self.heading(p,"Configurações do sistema","Edite o perfil do estabelecimento e configure a impressora.");b=self.bar(p);self.btn(b,"Editar perfil da loja",self.edit_profile).pack(side="left",padx=3);self.btn(b,"Configurar impressora",self.printer_settings,BLUE).pack(side="left",padx=3);self.btn(b,"Selecionar impressora padrão",self.choose_printer,PANEL2).pack(side="left",padx=3);self.btn(b,"Backup do banco de dados",self.backup,GREEN).pack(side="left",padx=3)
        self.settings_label=tk.Label(p,text="",bg=PANEL,fg=WHITE,justify="left",font=("Segoe UI",12),padx=20,pady=20);self.settings_label.pack(fill="x",padx=14,pady=15);self.refresh_settings()
    def get_setting(self,k):
        with db() as c:r=c.execute("SELECT value FROM settings WHERE key=?",(k,)).fetchone()
        return r[0] if r else ""
    def set_setting(self,k,v):
        with db() as c:c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",(k,v))
    def edit_profile(self):
        d=self.form("Perfil do estabelecimento",[("Nome",self.get_setting("restaurant")),("Endereço",self.get_setting("address")),("Telefone",self.get_setting("phone"))])
        if d:
            self.set_setting("restaurant",d["Nome"]);self.set_setting("address",d["Endereço"]);self.set_setting("phone",d["Telefone"]);self.refresh_settings()
    def printer_settings(self):
        if sys.platform=="win32":os.startfile("control printers")
        else:messagebox.showinfo("Impressoras","Configure a impressora nas configurações do sistema operacional.")
    def choose_printer(self):
        name=simpledialog.askstring("Impressora","Digite o nome exato da impressora padrão desejada:",initialvalue=self.get_setting("printer"),parent=self)
        if name is not None:self.set_setting("printer",name.strip());self.refresh_settings()
    def backup(self):
        dest=filedialog.asksaveasfilename(defaultextension=".db",filetypes=[("Banco SQLite","*.db")],initialfile="backup_mega_burger.db")
        if dest:
            import shutil;shutil.copy2(str(DB_PATH),dest);messagebox.showinfo("Backup","Backup salvo com sucesso.")
    def refresh_settings(self):self.settings_label.config(text="Estabelecimento: %s\nEndereço: %s\nTelefone: %s\nImpressora configurada: %s"%(self.get_setting("restaurant"),self.get_setting("address"),self.get_setting("phone"),self.get_setting("printer") or "Impressora padrão do Windows"))
    def build_security(self):
        p=self.pages["security"];self.heading(p,"Segurança e acesso","Altere usuário, senha e código de recuperação. Guarde o código em local seguro.");b=self.bar(p);self.btn(b,"Alterar usuário e senha",self.change_credentials).pack(side="left",padx=3);self.btn(b,"Alterar código de recuperação",self.change_recovery,BLUE).pack(side="left",padx=3);self.btn(b,"Bloquear / sair",self.logout,PANEL2).pack(side="left",padx=3)
        tk.Label(p,text="Acesso inicial: usuário admin | senha 123456\nCódigo de recuperação inicial: 12345678\nTroque esses dados no primeiro acesso.",bg=PANEL,fg=GOLD,justify="left",font=("Segoe UI",12),padx=20,pady=20).pack(fill="x",padx=14,pady=15)
    def change_credentials(self):
        with db() as c:u=c.execute("SELECT * FROM users LIMIT 1").fetchone()
        old=simpledialog.askstring("Confirmar identidade","Senha atual:",show="*",parent=self)
        if old is None:return
        if digest(old)!=u["password"]:return messagebox.showerror("Segurança","Senha atual incorreta.")
        username=simpledialog.askstring("Novo usuário","Digite o novo usuário:",initialvalue=u["username"],parent=self);password=simpledialog.askstring("Nova senha","Digite a nova senha:",show="*",parent=self)
        if username and password:
            try:
                with db() as c:c.execute("UPDATE users SET username=?,password=? WHERE id=?",(username.strip(),digest(password),u["id"]))
                self.user_login=username.strip();self.status_user.config(text="Olá, "+self.user_login);messagebox.showinfo("Segurança","Usuário e senha alterados.")
            except sqlite3.IntegrityError:messagebox.showerror("Segurança","Esse nome de usuário já está em uso.")
    def change_recovery(self):
        code=simpledialog.askstring("Novo código","Informe um novo código de recuperação:",show="*",parent=self)
        if code and len(code)>=6:
            with db() as c:c.execute("UPDATE users SET recovery=?",(digest(code),))
            messagebox.showinfo("Segurança","Código de recuperação atualizado. Guarde-o com cuidado.")
        elif code:messagebox.showwarning("Segurança","Use pelo menos 6 caracteres.")
    def logout(self):
        self.withdraw();d=Login(self);self.wait_window(d)
        if d.ok:self.deiconify()
        else:self.destroy()
    def print_order(self):
        oid=self.selected(self.orders_tree)
        if oid is None:return
        with db() as c:o=c.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone();items=c.execute("SELECT * FROM order_items WHERE order_id=?",(oid,)).fetchall()
        rows="".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"%(html.escape(x["product_name"]),x["qty"],money(x["price"]),money(x["qty"]*x["price"])) for x in items)
        self.print_html("Pedido_%s"%oid,"Comprovante do pedido #%s"%oid,"<p>Cliente: %s<br>Telefone: %s<br>Endereço: %s<br>Data: %s<br>Situação: %s</p><table><tr><th>Produto</th><th>Qtd.</th><th>Preço</th><th>Subtotal</th></tr>%s</table><h2>Total: %s</h2>"%(html.escape(o["customer"]),html.escape(o["phone"]),html.escape(o["address"]),o["created_at"],o["status"],rows,money(o["total"])))
    def print_finance(self):
        with db() as c:rows=c.execute("SELECT * FROM finance ORDER BY id DESC").fetchall()
        inc=sum(r["amount"] for r in rows if r["kind"]=="Entrada");out=sum(r["amount"] for r in rows if r["kind"]=="Saída")
        body="<h2>Entradas: %s | Saídas: %s | Saldo: %s</h2>"%(money(inc),money(out),money(inc-out))+"<table><tr><th>Data</th><th>Tipo</th><th>Categoria</th><th>Descrição</th><th>Valor</th></tr>"+"".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"%(r["created_at"],r["kind"],html.escape(r["category"]),html.escape(r["description"]),money(r["amount"])) for r in rows)+"</table>"
        self.print_html("Financeiro", "Demonstrativo financeiro",body)
    def print_report(self):self.print_html("Relatorio","Relatório gerencial",self.report_label.cget("text").replace("\n","<br>"))
    def print_html(self,filename,title,body):
        store="<style>body{font:14px Arial;margin:30px;color:#222}h1{color:#c71920}table{border-collapse:collapse;width:100%;margin-top:18px}td,th{border:1px solid #aaa;padding:8px;text-align:left}th{background:#eee}</style>"
        page="<!doctype html><html><meta charset='utf-8'><title>%s</title>%s<body><h1>%s</h1><h2>%s</h2>%s<script>window.onload=function(){window.print()}</script></body></html>"%(html.escape(title),store,html.escape(self.get_setting("restaurant")),html.escape(title),body)
        path=APP_DIR/(filename+".html");path.write_text(page,encoding="utf-8");webbrowser.open(path.as_uri())
    def refresh_all(self):
        self.refresh_products();self.refresh_clients();self.refresh_suppliers();self.refresh_orders();self.refresh_finance();self.refresh_reports();self.refresh_settings()
    def refresh_products(self):
        with db() as c:rows=c.execute("SELECT * FROM products ORDER BY name").fetchall()
        self.fill(self.products_tree,[(r["id"],r["name"],r["category"],money(r["price"]),r["stock"],r["supplier"]) for r in rows]);self.product_combo["values"]=["%s - %s (Estoque: %s)"%(r["id"],r["name"],r["stock"]) for r in rows if r["stock"]>0]
        if self.product_combo["values"] and self.product.get() not in self.product_combo["values"]:self.product.set(self.product_combo["values"][0])
    def refresh_clients(self):
        with db() as c:rows=c.execute("SELECT * FROM clients ORDER BY name").fetchall()
        self.fill(self.clients_tree,[(r["id"],r["name"],r["phone"],r["address"]) for r in rows])
    def refresh_suppliers(self):
        with db() as c:rows=c.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
        self.fill(self.suppliers_tree,[(r["id"],r["name"],r["phone"],r["notes"]) for r in rows])
    def refresh_orders(self):
        with db() as c:rows=c.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        data=[(r["id"],r["customer"],r["phone"],money(r["total"]),r["status"],r["created_at"]) for r in rows];self.fill(self.orders_tree,data);self.fill(self.delivery_tree,data)
    def refresh_finance(self):
        with db() as c:rows=c.execute("SELECT * FROM finance ORDER BY id DESC").fetchall()
        inc=sum(r["amount"] for r in rows if r["kind"]=="Entrada");out=sum(r["amount"] for r in rows if r["kind"]=="Saída")
        self.fill(self.finance_tree,[(r["id"],r["kind"],r["category"],r["description"],money(r["amount"]),r["created_at"]) for r in rows]);self.finance_summary.config(text="ENTRADAS: %s     SAÍDAS: %s     SALDO: %s"%(money(inc),money(out),money(inc-out)))
    def refresh_reports(self):
        with db() as c:
            orders=c.execute("SELECT COUNT(*),COALESCE(SUM(total),0) FROM orders WHERE status!='Cancelado'").fetchone();pend=c.execute("SELECT COUNT(*) FROM orders WHERE status='Pendente'").fetchone()[0];deliv=c.execute("SELECT COUNT(*) FROM orders WHERE status='Entregue'").fetchone()[0];products=c.execute("SELECT COUNT(*),COALESCE(SUM(stock),0) FROM products").fetchone();low=c.execute("SELECT COUNT(*) FROM products WHERE stock<=5").fetchone()[0];fin=c.execute("SELECT kind,COALESCE(SUM(amount),0) total FROM finance GROUP BY kind").fetchall()
        inc=sum(r["total"] for r in fin if r["kind"]=="Entrada");out=sum(r["total"] for r in fin if r["kind"]=="Saída");text="PEDIDOS ATIVOS: %s\nVENDAS REGISTRADAS: %s\nENTRADAS FINANCEIRAS: %s\nDESPESAS: %s\nSALDO: %s\nPEDIDOS PENDENTES: %s\nENTREGAS CONCLUÍDAS: %s\nPRODUTOS CADASTRADOS: %s\nUNIDADES EM ESTOQUE: %s\nPRODUTOS COM ESTOQUE BAIXO (≤ 5): %s"%(orders[0],money(orders[1]),money(inc),money(out),money(inc-out),pend,deliv,products[0],products[1],low)
        self.report_label.config(text=text);self.home_summary.config(text="PEDIDOS: %s       VENDAS: %s\n\nENTRADAS: %s       DESPESAS: %s       SALDO: %s\n\nPRODUTOS: %s       ESTOQUE BAIXO: %s"%(orders[0],money(orders[1]),money(inc),money(out),money(inc-out),products[0],low))

if __name__=="__main__":
    init_db();App().mainloop()
