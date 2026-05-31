import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
from collections import defaultdict
from datetime import datetime, date
import os

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors as rl_colors
    from reportlab.lib.units import mm
    REPORTLAB_AVAILABLE = True 
except ImportError:
    REPORTLAB_AVAILABLE = False

transactions = []; limits = {}; spending = defaultdict(float)
phone_to_upis = defaultdict(set); upi_to_phone = {}
investments = []; sip_entries = []; mutual_funds = []

# ── DUMMY DATA FOR INVESTMENTS / SIP / MF ─────────────────────────────────────
STOCK_OPTIONS = [
    "Reliance Industries",
    "Tata Consultancy Services (TCS)",
    "Infosys",
    "HDFC Bank",
    "ICICI Bank",
    "State Bank of India (SBI)",
    "Wipro",
    "Bharti Airtel",
    "Adani Enterprises",
    "Larsen & Toubro (L&T)",
    "Maruti Suzuki",
    "Hindustan Unilever (HUL)",
    "ITC Limited",
    "Bajaj Finance",
    "Asian Paints",
]

INVESTMENT_TYPES = [
    "Stocks",
    "Fixed Deposit (FD)",
    "Gold / SGB",
    "PPF",
    "Real Estate",
    "Crypto",
    "Bonds / NCD",
    "Other",
]

SIP_FUND_OPTIONS = [
    "Mirae Asset Large Cap Fund",
    "Axis Bluechip Fund",
    "SBI Small Cap Fund",
    "HDFC Mid-Cap Opportunities Fund",
    "Parag Parikh Flexi Cap Fund",
    "Kotak Emerging Equity Fund",
    "Nippon India Growth Fund",
    "ICICI Prudential Technology Fund",
    "Quant Small Cap Fund",
    "Canara Robeco Equity Tax Saver (ELSS)",
]

MF_FUND_OPTIONS = [
    "Mirae Asset Large Cap Fund",
    "Axis Bluechip Fund",
    "SBI Small Cap Fund",
    "HDFC Mid-Cap Opportunities Fund",
    "Parag Parikh Flexi Cap Fund",
    "Kotak Emerging Equity Fund",
    "Nippon India Growth Fund",
    "ICICI Prudential Technology Fund",
    "Quant Small Cap Fund",
    "Canara Robeco Equity Tax Saver (ELSS)",
    "UTI Nifty 50 Index Fund",
    "DSP Midcap Fund",
]

def upi_status(upi): return "Exceeded" if upi in limits and spending[upi] > limits[upi] else "OK"

def validate_phone(phone):
    c = phone.strip().replace(" ", "").replace("-", "")
    if not c: return True, ""
    if not c.isdigit(): return False, "Phone number must contain only digits."
    if len(c) not in (10, 12, 13): return False, "Phone must be 10 digits (or 12/13 with country code)."
    return True, c

def validate_date(date_str):
    if not date_str.strip(): return True, str(date.today())
    try:
        datetime.strptime(date_str.strip(), "%Y-%m-%d"); return True, date_str.strip()
    except ValueError: return False, "Date must be YYYY-MM-DD (e.g. 2024-03-15)"

def validate_amount(val):
    try:
        amt = float(val)
        return (False, "Amount must be greater than zero.") if amt <= 0 else (True, amt)
    except (ValueError, TypeError): return False, "Amount must be a valid number."

def save_data():
    with open("transactions.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Wallet", "UPI", "Amount", "Date"]); w.writerows(transactions)
    with open("limits.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["UPI", "Limit"])
        for upi, lmt in limits.items(): w.writerow([upi, lmt])
    with open("phone_links.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Phone", "UPI"])
        for ph, us in phone_to_upis.items():
            for upi in us: w.writerow([ph, upi])
    with open("investments.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Name", "Type", "Amount", "Date", "Notes"])
        for inv in investments: w.writerow([inv["name"], inv["type"], inv["amount"], inv["date"], inv["notes"]])
    with open("sip.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Name", "MonthlyAmt", "StartDate", "FundName"])
        for s in sip_entries: w.writerow([s["name"], s["monthly_amt"], s["start_date"], s["fund_name"]])
    with open("mutual_funds.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["FundName", "Invested", "CurrentVal", "Date"])
        for mf in mutual_funds: w.writerow([mf["fund_name"], mf["invested"], mf["current_val"], mf["date"]])
    messagebox.showinfo("Saved", "All data saved successfully!")

def load_data():
    try:
        transactions.clear(); spending.clear()
        with open("transactions.csv") as f:
            for r in csv.DictReader(f):
                t = (r["Wallet"], r["UPI"], float(r["Amount"]), r.get("Date", str(date.today())))
                transactions.append(t); spending[r["UPI"]] += float(r["Amount"])
        limits.clear()
        with open("limits.csv") as f:
            for r in csv.DictReader(f): limits[r["UPI"]] = float(r["Limit"])
        phone_to_upis.clear(); upi_to_phone.clear()
        try:
            with open("phone_links.csv") as f:
                for r in csv.DictReader(f):
                    phone_to_upis[r["Phone"]].add(r["UPI"]); upi_to_phone[r["UPI"]] = r["Phone"]
        except FileNotFoundError: pass
        investments.clear()
        try:
            with open("investments.csv") as f:
                for r in csv.DictReader(f):
                    investments.append({"name": r["Name"], "type": r["Type"], "amount": float(r["Amount"]), "date": r["Date"], "notes": r.get("Notes", "")})
        except FileNotFoundError: pass
        sip_entries.clear()
        try:
            with open("sip.csv") as f:
                for r in csv.DictReader(f):
                    sip_entries.append({"name": r["Name"], "monthly_amt": float(r["MonthlyAmt"]), "start_date": r["StartDate"], "fund_name": r["FundName"]})
        except FileNotFoundError: pass
        mutual_funds.clear()
        try:
            with open("mutual_funds.csv") as f:
                for r in csv.DictReader(f):
                    mutual_funds.append({"fund_name": r["FundName"], "invested": float(r["Invested"]), "current_val": float(r["CurrentVal"]), "date": r["Date"]})
        except FileNotFoundError: pass
        refresh_all(); messagebox.showinfo("Loaded", "Data loaded successfully!")
    except Exception as e: messagebox.showwarning("Error", f"No saved data found\n{e}")

def export_csv():
    path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")], title="Export Transactions as CSV")
    if not path: return
    try:
        with open(path, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["Wallet", "UPI", "Phone", "Amount", "Date", "Status"])
            for wallet, upi, amount, txn_date in transactions:
                w.writerow([wallet, upi, upi_to_phone.get(upi, ""), f"{amount:.2f}", txn_date, upi_status(upi)])
        messagebox.showinfo("Exported", f"Transactions exported to:\n{path}")
    except Exception as e: messagebox.showerror("Export Error", str(e))

def export_pdf():
    if not REPORTLAB_AVAILABLE:
        messagebox.showwarning("Missing Library", "reportlab is not installed.\nRun: pip install reportlab\nThen restart Spendora."); return
    path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf"), ("All Files", "*.*")], title="Export Report as PDF")
    if not path: return
    try:
        doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("title", parent=styles["Title"], fontSize=16, textColor=rl_colors.HexColor("#e94560"))
        head_style  = ParagraphStyle("head",  parent=styles["Heading2"], fontSize=11, textColor=rl_colors.HexColor("#003366"))
        ns = styles["Normal"]; story = []
        story.append(Paragraph("Spendora — UPI Budget Report", title_style))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ns))
        story.append(Spacer(1, 8*mm))
        total = sum(t[2] for t in transactions)
        n_ok  = sum(1 for u in spending if upi_status(u) == "OK")
        n_exc = sum(1 for u in spending if upi_status(u) == "Exceeded")
        story.append(Paragraph("Summary", head_style))
        summary_data = [["Total Spent", f"Rs.{total:,.2f}"], ["Total Transactions", str(len(transactions))],
                        ["UPIs OK", str(n_ok)], ["UPIs Exceeded", str(n_exc)], ["Linked Phones", str(len(phone_to_upis))]]
        def base_style(hdr_bg): return TableStyle([
            ("BACKGROUND", (0,0), (-1,0), rl_colors.HexColor(hdr_bg)), ("TEXTCOLOR", (0,0), (-1,0), rl_colors.white),
            ("GRID", (0,0), (-1,-1), 0.5, rl_colors.grey), ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
            ("FONTSIZE", (0,0), (-1,-1), 9), ("ROWBACKGROUNDS", (0,1), (-1,-1), [rl_colors.HexColor("#f5f5f5"), rl_colors.white]),
            ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6),
            ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)])
        s_t = Table(summary_data, colWidths=[80*mm, 80*mm]); s_t.setStyle(base_style("#003366"))
        story.append(s_t); story.append(Spacer(1, 6*mm))
        story.append(Paragraph("Transaction Details", head_style))
        txn_data = [["Wallet", "UPI", "Phone", "Amount (Rs.)", "Date", "Status"]]
        for wallet, upi, amount, txn_date in transactions:
            txn_data.append([wallet, upi, upi_to_phone.get(upi, "—"), f"{amount:,.2f}", txn_date, upi_status(upi)])
        txn_t = Table(txn_data, colWidths=[28*mm, 38*mm, 28*mm, 28*mm, 28*mm, 22*mm])
        txn_style = TableStyle([
            ("BACKGROUND", (0,0), (-1,0), rl_colors.HexColor("#1a1a2e")), ("TEXTCOLOR", (0,0), (-1,0), rl_colors.white),
            ("GRID", (0,0), (-1,-1), 0.4, rl_colors.HexColor("#cccccc")), ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
            ("FONTSIZE", (0,0), (-1,-1), 8), ("ROWBACKGROUNDS", (0,1), (-1,-1), [rl_colors.HexColor("#f9f9f9"), rl_colors.white]),
            ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5),
            ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)])
        for i, row in enumerate(txn_data[1:], 1):
            if row[5] == "Exceeded":
                txn_style.add("BACKGROUND", (0,i), (-1,i), rl_colors.HexColor("#fde8e8"))
                txn_style.add("TEXTCOLOR", (5,i), (5,i), rl_colors.HexColor("#cc0000"))
        txn_t.setStyle(txn_style); story.append(txn_t); story.append(Spacer(1, 6*mm))
        story.append(Paragraph("UPI Spending vs. Limits", head_style))
        limit_data = [["UPI ID", "Phone", "Spent (Rs.)", "Limit (Rs.)", "Status"]]
        for upi, spent in spending.items():
            limit_data.append([upi, upi_to_phone.get(upi, "—"), f"{spent:,.2f}", f"{limits[upi]:,.2f}" if upi in limits else "Not Set", upi_status(upi)])
        lim_t = Table(limit_data, colWidths=[48*mm, 35*mm, 35*mm, 35*mm, 27*mm])
        lim_style = TableStyle([
            ("BACKGROUND", (0,0), (-1,0), rl_colors.HexColor("#003366")), ("TEXTCOLOR", (0,0), (-1,0), rl_colors.white),
            ("GRID", (0,0), (-1,-1), 0.4, rl_colors.HexColor("#cccccc")), ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
            ("FONTSIZE", (0,0), (-1,-1), 8), ("ROWBACKGROUNDS", (0,1), (-1,-1), [rl_colors.HexColor("#f5f5f5"), rl_colors.white]),
            ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5),
            ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)])
        for i, row in enumerate(limit_data[1:], 1):
            if row[4] == "Exceeded": lim_style.add("BACKGROUND", (0,i), (-1,i), rl_colors.HexColor("#fde8e8"))
        lim_t.setStyle(lim_style); story.append(lim_t)
        if investments or sip_entries or mutual_funds:
            story.append(Spacer(1, 6*mm)); story.append(Paragraph("Investments & SIPs", head_style))
            if investments:
                inv_data = [["Name", "Type", "Amount (Rs.)", "Date", "Notes"]]
                for inv in investments: inv_data.append([inv["name"], inv["type"], f"{inv['amount']:,.2f}", inv["date"], inv["notes"]])
                inv_t = Table(inv_data, colWidths=[40*mm, 30*mm, 35*mm, 28*mm, 47*mm])
                inv_t.setStyle(TableStyle([
                    ("BACKGROUND", (0,0), (-1,0), rl_colors.HexColor("#0f3460")), ("TEXTCOLOR", (0,0), (-1,0), rl_colors.white),
                    ("GRID", (0,0), (-1,-1), 0.4, rl_colors.HexColor("#cccccc")), ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
                    ("FONTSIZE", (0,0), (-1,-1), 8), ("ROWBACKGROUNDS", (0,1), (-1,-1), [rl_colors.HexColor("#f0f8ff"), rl_colors.white]),
                    ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5),
                    ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]))
                story.append(inv_t)
        doc.build(story); messagebox.showinfo("Exported", f"PDF report saved to:\n{path}")
    except Exception as e: messagebox.showerror("PDF Export Error", str(e))

def link_upi_phone():
    win = tk.Toplevel(root); win.title("Link UPI ↔ Phone Number")
    win.geometry("440x340"); win.configure(bg="#1a1a2e"); win.resizable(False, False)
    tk.Label(win, text="Link UPI ↔ Phone Number", font=("Courier New", 13, "bold"), bg="#1a1a2e", fg="#00ff87").pack(pady=(14, 2))
    tk.Label(win, text="One phone can hold multiple UPI IDs (any wallet).", font=("Courier New", 8), bg="#1a1a2e", fg="#666").pack()
    frm = tk.Frame(win, bg="#1a1a2e"); frm.pack(pady=14, fill="x", padx=30)
    def row_widget(label):
        tk.Label(frm, text=label, bg="#1a1a2e", fg="#ccc", font=("Courier New", 9), anchor="w").pack(fill="x")
        e = tk.Entry(frm, font=("Courier New", 10), bg="#111", fg="white", insertbackground="white", relief="flat", highlightthickness=1, highlightbackground="#333")
        e.pack(fill="x", pady=(2, 8)); return e
    upi_e = row_widget("UPI ID  (e.g. rahul@upi)"); phone_e = row_widget("Phone Number  (10 digits)")
    info_lbl = tk.Label(win, text="", bg="#1a1a2e", fg="#f5a623", font=("Courier New", 9)); info_lbl.pack()
    def do_link():
        upi = upi_e.get().strip(); phone = phone_e.get().strip()
        if not upi: messagebox.showerror("Error", "Enter a UPI ID", parent=win); return
        if "@" not in upi: messagebox.showwarning("Warning", f"'{upi}' may be invalid (missing @). Proceeding.", parent=win)
        ok, phone = validate_phone(phone)
        if not ok: messagebox.showerror("Error", phone, parent=win); return
        if not phone: messagebox.showerror("Error", "Enter a phone number", parent=win); return
        if upi in upi_to_phone and upi_to_phone[upi] != phone:
            old = upi_to_phone[upi]; phone_to_upis[old].discard(upi); info_lbl.config(text=f"Re-linked: removed from {old}", fg="#e94560")
        phone_to_upis[phone].add(upi); upi_to_phone[upi] = phone
        info_lbl.config(text=f"Linked!\n  Phone : {phone}\n  UPIs  : {', '.join(phone_to_upis[phone])}", fg="#00ff87")
        upi_e.delete(0, tk.END); refresh_all()
    def show_all_links():
        sub = tk.Toplevel(win); sub.title("All Phone ↔ UPI Links"); sub.geometry("500x400"); sub.configure(bg="#0d0d0d")
        tk.Label(sub, text="All Registered Phone ↔ UPI Links", font=("Courier New", 11, "bold"), bg="#0d0d0d", fg="#f5a623").pack(pady=10)
        cols = ("Phone", "UPI IDs Linked", "Count")
        tree = ttk.Treeview(sub, columns=cols, show="headings", height=14)
        for c in cols: tree.heading(c, text=c)
        tree.column("Phone", width=130); tree.column("UPI IDs Linked", width=270); tree.column("Count", width=60)
        tree.pack(fill="both", expand=True, padx=12, pady=8)
        for ph, us in phone_to_upis.items(): tree.insert("", tk.END, values=(ph, ", ".join(sorted(us)), len(us)))
        if not phone_to_upis: tk.Label(sub, text="No links registered yet.", bg="#0d0d0d", fg="#888", font=("Courier New", 9)).pack()
    btn_row = tk.Frame(win, bg="#1a1a2e"); btn_row.pack(pady=8, padx=30, fill="x")
    tk.Button(btn_row, text="Link / Update", command=do_link, bg="#00ff87", fg="#000", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(side="left", expand=True, fill="x", padx=(0, 4))
    tk.Button(btn_row, text="View All Links", command=show_all_links, bg="#f5a623", fg="#000", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(side="left", expand=True, fill="x", padx=(4, 0))

def search_by_phone():
    query = phone_search_entry.get().strip().replace(" ", "").replace("-", "")
    if not query: update_split_tables(); status_label.config(text="Showing all transactions"); return
    ok, cleaned = validate_phone(query)
    if not ok: messagebox.showerror("Invalid Phone", cleaned); return
    query = cleaned if cleaned else query
    if query not in phone_to_upis or not phone_to_upis[query]:
        messagebox.showinfo("Not Found", f"No UPI IDs linked to phone: {query}\n\nUse 'Link UPI ↔ Phone' to add links."); return
    linked = phone_to_upis[query]; filtered = [t for t in transactions if t[1] in linked]
    update_split_tables(filtered); total = sum(t[2] for t in filtered)
    exceeded = [u for u in linked if upi_status(u) == "Exceeded"]
    status_label.config(text=f"Phone: {query}   UPIs: {', '.join(sorted(linked))}   {len(filtered)} txns   Total: Rs.{total:,.2f}" + (f"   Exceeded: {', '.join(exceeded)}" if exceeded else ""))

def clear_phone_search():
    phone_search_entry.delete(0, tk.END); update_split_tables(); status_label.config(text="Showing all transactions")

def set_limits():
    upi = limit_upi_entry.get().strip(); lmt = limit_amt_entry.get().strip()
    if not upi: messagebox.showerror("Error", "Enter a UPI ID"); return
    if "@" not in upi: messagebox.showwarning("Ambiguity Warning", f"'{upi}' looks invalid (missing @). Proceeding anyway.")
    if not lmt: messagebox.showerror("Error", "Enter a limit amount"); return
    ok, val = validate_amount(lmt)
    if not ok: messagebox.showerror("Error", val); return
    limits[upi] = val
    ph_info = f"\n  Phone    : {upi_to_phone[upi]}" if upi in upi_to_phone else ""
    messagebox.showinfo("Limit Saved", f"UPI      : {upi}\nLimit    : Rs.{limits[upi]:,.2f}\nSpent    : Rs.{spending[upi]:,.2f}\nStatus   : {upi_status(upi)}" + ph_info)
    limit_upi_entry.delete(0, tk.END); limit_amt_entry.delete(0, tk.END); refresh_all()

def add_transaction():
    wallet = wallet_var.get().strip(); upi = txn_upi_entry.get().strip()
    amt_raw = amount_entry.get().strip(); date_raw = date_entry.get().strip() or str(date.today())
    phone = phone_link_entry.get().strip()
    if not wallet or not upi: messagebox.showerror("Error", "Fill Wallet and UPI fields"); return
    if "@" not in upi: messagebox.showwarning("UPI Warning", f"'{upi}' may be invalid (missing @). Proceeding anyway.")
    ok_amt, amount = validate_amount(amt_raw)
    if not ok_amt: messagebox.showerror("Error", amount); return
    ok_date, txn_date = validate_date(date_raw)
    if not ok_date: messagebox.showerror("Error", txn_date); return
    if txn_date > str(date.today()):
        if not messagebox.askyesno("Future Date", f"Date {txn_date} is in the future. Continue?"): return
    if phone:
        ok, cp = validate_phone(phone)
        if not ok: messagebox.showerror("Error", cp); return
        if cp:
            if upi in upi_to_phone and upi_to_phone[upi] != cp:
                messagebox.showwarning("Phone Conflict", f"UPI '{upi}' is already linked to {upi_to_phone[upi]}.\nIt will NOT be re-linked to {cp} automatically.\nUse 'Link UPI ↔ Phone' to change it.")
            elif upi not in upi_to_phone:
                phone_to_upis[cp].add(upi); upi_to_phone[upi] = cp
    existing_wallets = {t[0] for t in transactions if t[1] == upi}
    if existing_wallets and wallet not in existing_wallets:
        messagebox.showwarning("Ambiguity Detected", f"UPI '{upi}' was previously used with wallet(s): {', '.join(existing_wallets)}\nNow using wallet '{wallet}'. Proceeding.")
    transactions.append((wallet, upi, amount, txn_date)); spending[upi] += amount
    if upi in limits and spending[upi] > limits[upi]:
        messagebox.showwarning("Limit Exceeded", f"Total limit exceeded for {upi}!\nSpent : Rs.{spending[upi]:,.2f}\nLimit : Rs.{limits[upi]:,.2f}")
    for e in [txn_upi_entry, amount_entry, phone_link_entry]: e.delete(0, tk.END)
    wallet_var.set(""); date_entry.delete(0, tk.END); date_entry.insert(0, str(date.today())); refresh_all()

def refresh_all(): update_dashboard(); update_split_tables()

def update_dashboard():
    total = sum(t[2] for t in transactions)
    n_ok = sum(1 for u in spending if upi_status(u) == "OK")
    n_exc = sum(1 for u in spending if upi_status(u) == "Exceeded")
    total_card.config(text=f"Total Spent\nRs.{total:,.2f}"); ok_card.config(text=f"UPIs OK\n{n_ok}")
    exc_card.config(text=f"Exceeded\n{n_exc}"); txn_card.config(text=f"Transactions\n{len(transactions)}")
    phones_card.config(text=f"Linked Phones\n{len(phone_to_upis)}")

def update_split_tables(data=None):
    for tree in (ok_tree, exc_tree):
        for row in tree.get_children(): tree.delete(row)
    for wallet, upi, amount, txn_date in (data if data is not None else transactions):
        ph = f"  [{upi_to_phone[upi]}]" if upi in upi_to_phone else ""
        (exc_tree if upi_status(upi) == "Exceeded" else ok_tree).insert("", tk.END, values=(wallet, upi + ph, f"Rs.{amount:,.2f}", txn_date))
    ok_lbl.config(text=f"  OK Transactions  ({len(ok_tree.get_children())})")
    exc_lbl.config(text=f"  Exceeded Transactions  ({len(exc_tree.get_children())})")

def sort_low_to_high(): update_split_tables(sorted(transactions, key=lambda x: x[2])); status_label.config(text="Greedy Sort: Low to High Amount applied")
def sort_high_to_low(): update_split_tables(sorted(transactions, key=lambda x: x[2], reverse=True)); status_label.config(text="Greedy Sort: High to Low Amount applied")

def filter_by_upi():
    query = upi_search_entry.get().strip()
    if not query: update_split_tables(); status_label.config(text="Showing all transactions"); return
    if "@" not in query: messagebox.showwarning("Search Warning", f"'{query}' may not be a valid UPI (missing @).\nSearching anyway...")
    filtered = [t for t in transactions if t[1] == query]
    if not filtered: messagebox.showinfo("Not Found", f"No transactions found for UPI: {query}\n\nTip: UPI search is case-sensitive."); return
    update_split_tables(filtered); total = sum(t[2] for t in filtered)
    status_label.config(text=f"UPI: {query}   {len(filtered)} txns   Total: Rs.{total:,.2f}   Status: {upi_status(query)}")

def clear_search(): upi_search_entry.delete(0, tk.END); update_split_tables(); status_label.config(text="Showing all transactions")

def backtrack_exceeded():
    win = tk.Toplevel(root); win.title("Backtracking: Exceeded Transactions by Date Range")
    win.geometry("740x530"); win.configure(bg="#1a1a2e")
    tk.Label(win, text="Backtracking — Exceeded Transactions", font=("Courier New", 13, "bold"), bg="#1a1a2e", fg="#e94560").pack(pady=10)
    tk.Label(win, text="Recursively explores all transactions, prunes non-matching UPI/date nodes.", font=("Courier New", 8), bg="#1a1a2e", fg="#888").pack()
    frm = tk.Frame(win, bg="#1a1a2e"); frm.pack(pady=10)
    entries = []
    for col, (lbl_text, dflt) in enumerate(zip(["UPI ID:", "From (YYYY-MM-DD):", "To (YYYY-MM-DD):"], ["", "2024-01-01", str(date.today())])):
        tk.Label(frm, text=lbl_text, bg="#1a1a2e", fg="white", font=("Courier New", 9)).grid(row=0, column=col, padx=8)
        e = tk.Entry(frm, width=20, font=("Courier New", 9), bg="#16213e", fg="white", insertbackground="white")
        e.insert(0, dflt); e.grid(row=1, column=col, padx=8); entries.append(e)
    bt_upi, bt_from, bt_to = entries
    cols = ("Wallet", "UPI", "Amount", "Date", "Status")
    res_tree = ttk.Treeview(win, columns=cols, show="headings", height=14)
    for c in cols: res_tree.heading(c, text=c); res_tree.column(c, width=132)
    res_tree.pack(fill="both", expand=True, padx=14, pady=8)
    summary = tk.Label(win, text="", bg="#1a1a2e", fg="#f5a623", font=("Courier New", 10, "bold")); summary.pack(pady=4)
    def run_backtrack():
        for row in res_tree.get_children(): res_tree.delete(row)
        upi_q = bt_upi.get().strip(); from_s = bt_from.get().strip(); to_s = bt_to.get().strip()
        ok_f, _ = validate_date(from_s); ok_t, _ = validate_date(to_s)
        if not ok_f or not ok_t: messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD.", parent=win); return
        try:
            d_from = datetime.strptime(from_s, "%Y-%m-%d").date(); d_to = datetime.strptime(to_s, "%Y-%m-%d").date()
        except ValueError: messagebox.showerror("Error", "Invalid date format", parent=win); return
        if d_from > d_to: messagebox.showerror("Error", "From date cannot be after To date.", parent=win); return
        if not transactions: messagebox.showinfo("No Data", "No transactions to search.", parent=win); return
        found = []; exc_sum = 0.0
        def backtrack(idx, running):
            nonlocal exc_sum
            if idx == len(transactions): return
            wallet, upi, amt, dt_str = transactions[idx]
            try: txn_d = datetime.strptime(dt_str, "%Y-%m-%d").date()
            except ValueError: backtrack(idx + 1, running); return
            if (upi_q and upi != upi_q) or not (d_from <= txn_d <= d_to): backtrack(idx + 1, running); return
            if upi_status(upi) == "Exceeded": found.append((wallet, upi, amt, dt_str, "Exceeded")); exc_sum += amt
            backtrack(idx + 1, running + amt)
        backtrack(0, 0.0)
        for rec in found: res_tree.insert("", tk.END, values=(rec[0], rec[1], f"Rs.{rec[2]:,.2f}", rec[3], rec[4]))
        summary.config(text=f"Found {len(found)} exceeded transactions   Total Exceeded Amount: Rs.{exc_sum:,.2f}" if found else "No exceeded transactions found for given criteria.")
    tk.Button(frm, text="Run Backtrack", command=run_backtrack, bg="#e94560", fg="white", font=("Courier New", 9, "bold"), relief="flat").grid(row=1, column=3, padx=10)

def greedy_optimizer():
    win = tk.Toplevel(root); win.title("Greedy Budget Optimizer")
    win.geometry("540x520"); win.configure(bg="#0f3460")
    tk.Label(win, text="Greedy Budget Optimizer", font=("Courier New", 14, "bold"), bg="#0f3460", fg="#e94560").pack(pady=10)
    tk.Label(win, text="Allocates budget greedily across UPI IDs (heaviest spender first)", font=("Courier New", 8), bg="#0f3460", fg="#aaa").pack()
    tk.Label(win, text="Total Monthly Budget Rs.:", bg="#0f3460", fg="white", font=("Courier New", 10)).pack(pady=(10, 2))
    budget_e = tk.Entry(win, width=14, font=("Courier New", 11), bg="#16213e", fg="white", insertbackground="white"); budget_e.pack()
    out = tk.Text(win, height=20, bg="#0d0d0d", fg="#a8ff78", font=("Courier New", 10), bd=0); out.pack(fill="both", expand=True, padx=15, pady=10)
    def run_greedy():
        ok_b, budget = validate_amount(budget_e.get())
        if not ok_b: messagebox.showerror("Error", "Enter valid budget", parent=win); return
        if not spending: messagebox.showinfo("No Data", "No transactions recorded yet.", parent=win); return
        upi_spends = sorted(spending.items(), key=lambda x: x[1], reverse=True)
        total_spent = sum(spending.values()) or 1; remaining = budget
        out.delete("1.0", tk.END)
        out.insert(tk.END, f"{'─'*46}\n  Monthly Budget  : Rs.{budget:,.2f}\n  Total Recorded  : Rs.{total_spent:,.2f}\n{'─'*46}\n\n  Greedy Allocation (Heaviest UPI First):\n\n")
        for upi, spent in upi_spends:
            share = min(remaining, round((spent / total_spent) * budget, 2)); remaining -= share
            bar = "=" * int(share / budget * 26); flag = "[!]" if upi_status(upi) == "Exceeded" else "[ok]"
            ph = f"  Phone: {upi_to_phone[upi]}" if upi in upi_to_phone else ""
            out.insert(tk.END, f"  {flag} {upi}{ph}\n       Recorded : Rs.{spent:,.2f}\n       Suggested: Rs.{share:,.2f}  [{bar}]\n\n")
            if remaining <= 0: break
        out.insert(tk.END, f"{'─'*46}\n  Savings / Unallocated : Rs.{max(0, remaining):,.2f}\n{'─'*46}\n")
    tk.Button(win, text="Run Greedy", command=run_greedy, bg="#e94560", fg="white", font=("Courier New", 11, "bold"), relief="flat").pack(pady=5)

def dp_optimal_allocation():
    win = tk.Toplevel(root); win.title("DP: Optimal UPI Funding")
    win.geometry("580x520"); win.configure(bg="#1a1a2e")
    tk.Label(win, text="DP: 0/1 Knapsack — Optimal UPI Funding", font=("Courier New", 13, "bold"), bg="#1a1a2e", fg="#f5a623").pack(pady=10)
    tk.Label(win, text="Selects which UPI IDs to fully fund to maximise coverage utility.", font=("Courier New", 8), bg="#1a1a2e", fg="#888").pack()
    tk.Label(win, text="Monthly Budget Rs.:", bg="#1a1a2e", fg="white", font=("Courier New", 10)).pack(pady=(10, 2))
    bdg_e = tk.Entry(win, width=12, font=("Courier New", 11), bg="#16213e", fg="white", insertbackground="white"); bdg_e.pack()
    out = tk.Text(win, height=20, bg="#0d0d0d", fg="#00ff87", font=("Courier New", 10), bd=0); out.pack(fill="both", expand=True, padx=15, pady=10)
    def run_dp():
        ok_b, W_f = validate_amount(bdg_e.get())
        if not ok_b: messagebox.showerror("Error", "Enter valid budget", parent=win); return
        W = int(W_f)
        if not spending: messagebox.showinfo("No Data", "Add transactions first.", parent=win); return
        upi_list = list(spending.keys()); costs = [max(1, int(spending[u])) for u in upi_list]
        utilities = [10 if upi_status(u) == "Exceeded" else 5 for u in upi_list]
        n, W_cap = len(upi_list), min(W, 50000)
        dp = [[0] * (W_cap + 1) for _ in range(n + 1)]
        for i in range(1, n + 1):
            for w in range(W_cap + 1):
                dp[i][w] = dp[i-1][w]
                if costs[i-1] <= w: dp[i][w] = max(dp[i][w], dp[i-1][w - costs[i-1]] + utilities[i-1])
        selected, w = [], W_cap
        for i in range(n, 0, -1):
            if dp[i][w] != dp[i-1][w]: selected.append(i-1); w -= costs[i-1]
        out.delete("1.0", tk.END)
        out.insert(tk.END, f"{'─'*46}\n  Budget      : Rs.{W:,}\n  UPIs found  : {n}   Max Utility: {dp[n][W_cap]}\n{'─'*46}\n\n  DP-Optimal UPIs to Fund:\n\n")
        total_cost = 0
        if not selected: out.insert(tk.END, "  No UPIs can be fully funded within this budget.\n")
        for idx in reversed(selected):
            flag = "[!]" if upi_status(upi_list[idx]) == "Exceeded" else "[ok]"
            ph = f"  Phone: {upi_to_phone[upi_list[idx]]}" if upi_list[idx] in upi_to_phone else ""
            out.insert(tk.END, f"  {flag} {upi_list[idx]}{ph}\n       Cost: Rs.{costs[idx]:,}   Utility: {utilities[idx]}\n\n")
            total_cost += costs[idx]
        out.insert(tk.END, f"{'─'*46}\n  Total Allocated : Rs.{total_cost:,}\n  Remaining       : Rs.{max(0, W - total_cost):,}\n\n  Algorithm: 0/1 Knapsack  O(n x W)\n")
    tk.Button(win, text="Run DP", command=run_dp, bg="#f5a623", fg="#000", font=("Courier New", 11, "bold"), relief="flat").pack(pady=5)

def open_investments():
    win = tk.Toplevel(root); win.title("Investments / SIP / Mutual Funds")
    win.geometry("900x640"); win.configure(bg="#0d0d0d"); win.resizable(True, True)
    tk.Label(win, text="Investment Tracker", font=("Courier New", 14, "bold"), bg="#0d0d0d", fg="#f5a623").pack(pady=(12, 2))
    tk.Label(win, text="Track Investments · SIPs · Mutual Funds", font=("Courier New", 8), bg="#0d0d0d", fg="#555").pack()
    tk.Frame(win, bg="#f5a623", height=2).pack(fill="x", padx=14, pady=6)
    notebook = ttk.Notebook(win); notebook.pack(fill="both", expand=True, padx=14, pady=8)

    def styled_combo(parent, values, width=22, row=0, col=0):
        """Helper: styled readonly combobox"""
        cb = ttk.Combobox(parent, values=values, width=width, font=("Courier New", 9), state="readonly")
        cb.grid(row=row+1, column=col, padx=8, pady=(0, 6), sticky="w")
        if values: cb.set(values[0])
        return cb

    def lbl_e(parent, text, row, col, width=18, default=""):
        tk.Label(parent, text=text, bg=parent.cget("bg"), fg="#ccc", font=("Courier New", 8)).grid(row=row, column=col, padx=8, pady=2, sticky="w")
        e = tk.Entry(parent, width=width, font=("Courier New", 9), bg="#111", fg="white", insertbackground="white", relief="flat", highlightthickness=1, highlightbackground="#333")
        e.insert(0, default); e.grid(row=row+1, column=col, padx=8, pady=(0,6), sticky="w"); return e

    def lbl_c(parent, text, row, col, values, width=22):
        """Helper: label + combobox combo"""
        tk.Label(parent, text=text, bg=parent.cget("bg"), fg="#ccc", font=("Courier New", 8)).grid(row=row, column=col, padx=8, pady=2, sticky="w")
        cb = ttk.Combobox(parent, values=values, width=width, font=("Courier New", 9), state="readonly")
        cb.grid(row=row+1, column=col, padx=8, pady=(0,6), sticky="w")
        if values: cb.set(values[0])
        return cb

    # ── INVESTMENTS TAB ──────────────────────────────────────────────────────
    tab_inv = tk.Frame(notebook, bg="#111"); notebook.add(tab_inv, text="  Investments  ")
    form_inv = tk.Frame(tab_inv, bg="#1a1a2e"); form_inv.pack(fill="x", padx=12, pady=8)

    # Company name as dropdown
    inv_name = lbl_c(form_inv, "Company / Stock  (select or type)", 0, 0, STOCK_OPTIONS, width=28)
    inv_name.config(state="normal")  # allow typing custom name too

    # Investment type as dropdown
    inv_type = lbl_c(form_inv, "Investment Type", 0, 1, INVESTMENT_TYPES, width=22)

    inv_amt  = lbl_e(form_inv, "Amount Rs.", 0, 2, width=14)
    inv_date = lbl_e(form_inv, "Date YYYY-MM-DD", 0, 3, default=str(date.today()))
    inv_notes = lbl_e(form_inv, "Notes (optional)", 2, 0, width=60)

    inv_cols = ("Name", "Type", "Amount", "Date", "Notes")
    inv_tree = ttk.Treeview(tab_inv, columns=inv_cols, show="headings", height=12)
    for c in inv_cols: inv_tree.heading(c, text=c); inv_tree.column(c, width=165)
    inv_sb = ttk.Scrollbar(tab_inv, orient="vertical", command=inv_tree.yview); inv_tree.configure(yscrollcommand=inv_sb.set)
    inv_tree.pack(side="left", fill="both", expand=True, padx=(12,0), pady=4); inv_sb.pack(side="left", fill="y", pady=4)
    inv_total_lbl = tk.Label(tab_inv, text="Total Invested: Rs.0", bg="#111", fg="#f5a623", font=("Courier New", 10, "bold")); inv_total_lbl.pack(anchor="e", padx=14, pady=2)

    def refresh_inv_tree():
        for row in inv_tree.get_children(): inv_tree.delete(row)
        total = 0.0
        for inv in investments:
            inv_tree.insert("", tk.END, values=(inv["name"], inv["type"], f"Rs.{inv['amount']:,.2f}", inv["date"], inv["notes"])); total += inv["amount"]
        inv_total_lbl.config(text=f"Total Invested: Rs.{total:,.2f}")

    def add_investment():
        name = inv_name.get().strip(); itype = inv_type.get().strip(); notes = inv_notes.get().strip()
        if not name: messagebox.showerror("Error", "Select or enter a company/investment name.", parent=win); return
        if not itype: messagebox.showerror("Error", "Select investment type.", parent=win); return
        ok_a, amt = validate_amount(inv_amt.get())
        if not ok_a: messagebox.showerror("Error", amt, parent=win); return
        ok_d, dt = validate_date(inv_date.get())
        if not ok_d: messagebox.showerror("Error", dt, parent=win); return
        investments.append({"name": name, "type": itype, "amount": amt, "date": dt, "notes": notes})
        inv_amt.delete(0, tk.END); inv_notes.delete(0, tk.END)
        inv_date.delete(0, tk.END); inv_date.insert(0, str(date.today())); refresh_inv_tree(); update_dashboard()

    def del_investment():
        sel = inv_tree.selection()
        if not sel: messagebox.showinfo("Select", "Select a row to delete.", parent=win); return
        idx = inv_tree.index(sel[0])
        if 0 <= idx < len(investments): del investments[idx]
        refresh_inv_tree()

    btn_row_inv = tk.Frame(tab_inv, bg="#111"); btn_row_inv.pack(fill="x", padx=12, pady=4)
    tk.Button(btn_row_inv, text="Add Investment", command=add_investment, bg="#f5a623", fg="#000", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(side="left", padx=(0,6))
    tk.Button(btn_row_inv, text="Delete Selected", command=del_investment, bg="#e94560", fg="white", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(side="left")
    refresh_inv_tree()

    # ── SIP TAB ──────────────────────────────────────────────────────────────
    tab_sip = tk.Frame(notebook, bg="#111"); notebook.add(tab_sip, text="  SIP  ")
    form_sip = tk.Frame(tab_sip, bg="#16213e"); form_sip.pack(fill="x", padx=12, pady=8)

    sip_name  = lbl_e(form_sip, "SIP Label / Your Name", 0, 0, width=20)
    sip_mamt  = lbl_e(form_sip, "Monthly Amount Rs.", 0, 1, width=14)
    sip_start = lbl_e(form_sip, "Start Date YYYY-MM-DD", 0, 2, default=str(date.today()))

    # Fund name as dropdown
    sip_fund  = lbl_c(form_sip, "Fund Name  (select or type)", 0, 3, SIP_FUND_OPTIONS, width=30)
    sip_fund.config(state="normal")  # allow custom entry too

    sip_cols = ("SIP Name", "Monthly Rs.", "Start Date", "Fund", "Months", "Total Invested")
    sip_tree = ttk.Treeview(tab_sip, columns=sip_cols, show="headings", height=12)
    for c in sip_cols: sip_tree.heading(c, text=c); sip_tree.column(c, width=130)
    sip_sb = ttk.Scrollbar(tab_sip, orient="vertical", command=sip_tree.yview); sip_tree.configure(yscrollcommand=sip_sb.set)
    sip_tree.pack(side="left", fill="both", expand=True, padx=(12,0), pady=4); sip_sb.pack(side="left", fill="y", pady=4)

    def refresh_sip_tree():
        for row in sip_tree.get_children(): sip_tree.delete(row)
        today = date.today()
        for s in sip_entries:
            try:
                start = datetime.strptime(s["start_date"], "%Y-%m-%d").date()
                months = max(1, (today.year - start.year) * 12 + (today.month - start.month))
            except ValueError: months = 0
            sip_tree.insert("", tk.END, values=(s["name"], f"Rs.{s['monthly_amt']:,.2f}", s["start_date"], s["fund_name"], months, f"Rs.{s['monthly_amt']*months:,.2f}"))

    def add_sip():
        name = sip_name.get().strip(); fund = sip_fund.get().strip()
        if not name: messagebox.showerror("Error", "Enter SIP label.", parent=win); return
        if not fund: messagebox.showerror("Error", "Select or enter a fund name.", parent=win); return
        ok_a, mamt = validate_amount(sip_mamt.get())
        if not ok_a: messagebox.showerror("Error", mamt, parent=win); return
        ok_d, dt = validate_date(sip_start.get())
        if not ok_d: messagebox.showerror("Error", dt, parent=win); return
        sip_entries.append({"name": name, "monthly_amt": mamt, "start_date": dt, "fund_name": fund})
        sip_name.delete(0, tk.END); sip_mamt.delete(0, tk.END)
        sip_start.delete(0, tk.END); sip_start.insert(0, str(date.today())); refresh_sip_tree()

    def del_sip():
        sel = sip_tree.selection()
        if not sel: messagebox.showinfo("Select", "Select a row to delete.", parent=win); return
        idx = sip_tree.index(sel[0])
        if 0 <= idx < len(sip_entries): del sip_entries[idx]
        refresh_sip_tree()

    btn_row_sip = tk.Frame(tab_sip, bg="#111"); btn_row_sip.pack(fill="x", padx=12, pady=4)
    tk.Button(btn_row_sip, text="Add SIP", command=add_sip, bg="#00ff87", fg="#000", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(side="left", padx=(0,6))
    tk.Button(btn_row_sip, text="Delete Selected", command=del_sip, bg="#e94560", fg="white", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(side="left")
    refresh_sip_tree()

    # ── MUTUAL FUNDS TAB ─────────────────────────────────────────────────────
    tab_mf = tk.Frame(notebook, bg="#111"); notebook.add(tab_mf, text="  Mutual Funds  ")
    form_mf = tk.Frame(tab_mf, bg="#0f3460"); form_mf.pack(fill="x", padx=12, pady=8)

    # Fund name as dropdown
    mf_fund = lbl_c(form_mf, "Fund Name  (select or type)", 0, 0, MF_FUND_OPTIONS, width=30)
    mf_fund.config(state="normal")

    mf_inv  = lbl_e(form_mf, "Amount Invested Rs.", 0, 1, width=14)
    mf_cur  = lbl_e(form_mf, "Current Value Rs.", 0, 2, width=14)
    mf_date = lbl_e(form_mf, "Date YYYY-MM-DD", 0, 3, default=str(date.today()))

    mf_cols = ("Fund Name", "Invested", "Current Value", "P&L", "Return %", "Date")
    mf_tree = ttk.Treeview(tab_mf, columns=mf_cols, show="headings", height=12)
    for c in mf_cols: mf_tree.heading(c, text=c); mf_tree.column(c, width=140)
    mf_sb = ttk.Scrollbar(tab_mf, orient="vertical", command=mf_tree.yview); mf_tree.configure(yscrollcommand=mf_sb.set)
    mf_tree.pack(side="left", fill="both", expand=True, padx=(12,0), pady=4); mf_sb.pack(side="left", fill="y", pady=4)

    def refresh_mf_tree():
        for row in mf_tree.get_children(): mf_tree.delete(row)
        for mf in mutual_funds:
            pnl = mf["current_val"] - mf["invested"]; ret_pct = (pnl / mf["invested"] * 100) if mf["invested"] > 0 else 0
            mf_tree.insert("", tk.END, values=(mf["fund_name"], f"Rs.{mf['invested']:,.2f}", f"Rs.{mf['current_val']:,.2f}", f"Rs.{pnl:,.2f}", f"{ret_pct:.2f}%", mf["date"]))

    def add_mf():
        fund = mf_fund.get().strip()
        if not fund: messagebox.showerror("Error", "Select or enter a fund name.", parent=win); return
        ok_i, inv_v = validate_amount(mf_inv.get())
        if not ok_i: messagebox.showerror("Error", inv_v, parent=win); return
        ok_c, cur_v = validate_amount(mf_cur.get())
        if not ok_c: messagebox.showerror("Error", cur_v, parent=win); return
        ok_d, dt = validate_date(mf_date.get())
        if not ok_d: messagebox.showerror("Error", dt, parent=win); return
        mutual_funds.append({"fund_name": fund, "invested": inv_v, "current_val": cur_v, "date": dt})
        mf_inv.delete(0, tk.END); mf_cur.delete(0, tk.END)
        mf_date.delete(0, tk.END); mf_date.insert(0, str(date.today())); refresh_mf_tree()

    def del_mf():
        sel = mf_tree.selection()
        if not sel: messagebox.showinfo("Select", "Select a row to delete.", parent=win); return
        idx = mf_tree.index(sel[0])
        if 0 <= idx < len(mutual_funds): del mutual_funds[idx]
        refresh_mf_tree()

    btn_row_mf = tk.Frame(tab_mf, bg="#111"); btn_row_mf.pack(fill="x", padx=12, pady=4)
    tk.Button(btn_row_mf, text="Add Fund", command=add_mf, bg="#7ec8e3", fg="#000", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(side="left", padx=(0,6))
    tk.Button(btn_row_mf, text="Delete Selected", command=del_mf, bg="#e94560", fg="white", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(side="left")
    refresh_mf_tree()

def open_analytics():
    try:
        import matplotlib; matplotlib.use("TkAgg")
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        import numpy as np
    except ImportError:
        messagebox.showwarning("Missing Library", "matplotlib is not installed.\nRun: pip install matplotlib\nThen restart Spendora."); return
    win = tk.Toplevel(root); win.title("Spendora Analytics"); win.geometry("980x680"); win.configure(bg="#0d0d0d")
    tk.Label(win, text="Analytics Dashboard", font=("Courier New", 14, "bold"), bg="#0d0d0d", fg="#f5a623").pack(pady=(10, 2))
    tk.Frame(win, bg="#f5a623", height=2).pack(fill="x", padx=14, pady=4)
    btn_bar = tk.Frame(win, bg="#0d0d0d"); btn_bar.pack(pady=6)
    view_btns = {}
    for label, val in [("By UPI", "upi"), ("By Phone", "phone"), ("By Wallet", "wallet"), ("Monthly Trend", "monthly")]:
        b = tk.Button(btn_bar, text=label, command=lambda v=val: switch_view(v), bg="#1a1a2e", fg="#aaa", font=("Courier New", 9, "bold"), relief="flat", padx=10, pady=4, cursor="hand2")
        b.pack(side="left", padx=3); view_btns[val] = b
    fig, ax = plt.subplots(figsize=(9, 4.0)); fig.patch.set_facecolor("#0d0d0d")
    canvas_widget = FigureCanvasTkAgg(fig, master=win); canvas_widget.get_tk_widget().pack(fill="both", expand=True, padx=14, pady=4)
    card_frame = tk.Frame(win, bg="#0d0d0d"); card_frame.pack(fill="x", padx=14, pady=(4, 10))
    summary_labels = {}
    for key, title in [("total", "Total Spent"), ("top", "Top UPI"), ("exc", "Exceeded"), ("txns", "Transactions")]:
        cf = tk.Frame(card_frame, bg="#1a1a2e", padx=14, pady=8); cf.pack(side="left", expand=True, fill="x", padx=4)
        tk.Label(cf, text=title, bg="#1a1a2e", fg="#555", font=("Courier New", 8)).pack()
        lbl_w = tk.Label(cf, text="—", bg="#1a1a2e", fg="#f5a623", font=("Courier New", 11, "bold")); lbl_w.pack()
        summary_labels[key] = lbl_w
    def update_summary():
        total = sum(t[2] for t in transactions); top = max(spending, key=spending.get) if spending else "—"
        exc = sum(1 for u in spending if upi_status(u) == "Exceeded")
        summary_labels["total"].config(text=f"Rs.{total:,.0f}"); summary_labels["top"].config(text=top)
        summary_labels["exc"].config(text=str(exc), fg="#e94560" if exc > 0 else "#00ff87")
        summary_labels["txns"].config(text=str(len(transactions)))
    def highlight_btn(active):
        for k, b in view_btns.items(): b.config(bg="#e94560" if k == active else "#1a1a2e", fg="white" if k == active else "#aaa")
    def draw_bar(labels, values, colors, title):
        ax.clear(); ax.set_facecolor("#111111"); fig.patch.set_facecolor("#0d0d0d")
        if not labels:
            ax.text(0.5, 0.5, "No data yet.\nAdd transactions first.", transform=ax.transAxes, ha="center", va="center", color="#555", fontsize=11, fontfamily="monospace")
            canvas_widget.draw(); return
        x = np.arange(len(labels)); bars = ax.bar(x, values, color=colors, width=0.55, zorder=3)
        ax.set_xticks(x); ax.set_xticklabels(labels, rotation=28, ha="right", fontsize=9, color="#aaa", fontfamily="monospace")
        ax.set_ylabel("Amount (Rs.)", color="#555", fontsize=9, fontfamily="monospace")
        ax.set_title(title, color="#f5a623", fontsize=11, fontfamily="monospace", pad=10)
        ax.tick_params(colors="#555"); ax.yaxis.set_tick_params(labelcolor="#aaa", labelsize=8)
        ax.spines[:].set_color("#222"); ax.grid(axis="y", color="#222", zorder=0)
        max_val = max(values) if values else 1
        for bar, val in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max_val*0.015, f"Rs.{val:,.0f}", ha="center", va="bottom", fontsize=8, color="#ccc", fontfamily="monospace")
        fig.tight_layout(); canvas_widget.draw()
    def draw_line(labels, values, title):
        ax.clear(); ax.set_facecolor("#111111"); fig.patch.set_facecolor("#0d0d0d")
        if not labels:
            ax.text(0.5, 0.5, "No data yet.", transform=ax.transAxes, ha="center", va="center", color="#555", fontsize=11)
            canvas_widget.draw(); return
        x = range(len(labels))
        ax.plot(list(x), values, color="#378add", linewidth=2.2, marker="o", markersize=6, markerfacecolor="#f5a623", zorder=3)
        ax.fill_between(list(x), values, alpha=0.12, color="#378add")
        ax.set_xticks(list(x)); ax.set_xticklabels(labels, rotation=28, ha="right", fontsize=9, color="#aaa", fontfamily="monospace")
        ax.set_ylabel("Amount (Rs.)", color="#555", fontsize=9)
        ax.set_title(title, color="#f5a623", fontsize=11, fontfamily="monospace", pad=10)
        ax.tick_params(colors="#555"); ax.yaxis.set_tick_params(labelcolor="#aaa", labelsize=8)
        ax.spines[:].set_color("#222"); ax.grid(color="#1e1e1e", zorder=0)
        max_val = max(values) if values else 1
        for i, val in enumerate(values):
            ax.text(i, val + max_val*0.015, f"Rs.{val:,.0f}", ha="center", va="bottom", fontsize=8, color="#ccc", fontfamily="monospace")
        fig.tight_layout(); canvas_widget.draw()
    def switch_view(v):
        highlight_btn(v); update_summary()
        if v == "upi":
            items = sorted(spending.items(), key=lambda x: x[1], reverse=True) if spending else []
            draw_bar([i[0] for i in items], [i[1] for i in items], ["#e94560" if upi_status(u) == "Exceeded" else "#00b87a" for u, _ in items], "Spending by UPI ID  (green = ok, red = exceeded)")
        elif v == "phone":
            ps = defaultdict(float)
            for _, upi, amt, _ in transactions: ps[upi_to_phone.get(upi, "Unlinked")] += amt
            items = sorted(ps.items(), key=lambda x: x[1], reverse=True) if ps else []
            draw_bar([i[0] for i in items], [i[1] for i in items], ["#378add"] * len(items), "Spending by Phone Number")
        elif v == "wallet":
            ws = defaultdict(float)
            for wallet, _, amt, _ in transactions: ws[wallet] += amt
            pal = ["#f5a623", "#378add", "#e94560", "#7ec8e3", "#00b87a"]
            items = sorted(ws.items(), key=lambda x: x[1], reverse=True) if ws else []
            draw_bar([i[0] for i in items], [i[1] for i in items], [pal[i % len(pal)] for i in range(len(items))], "Spending by Wallet")
        elif v == "monthly":
            monthly = defaultdict(float)
            for _, _, amt, dt in transactions:
                try: monthly[datetime.strptime(dt, "%Y-%m-%d").strftime("%Y-%m")] += amt
                except ValueError: pass
            keys = sorted(monthly.keys())
            draw_line(keys, [monthly[k] for k in keys], "Monthly Spending Trend")
    switch_view("upi")

# ── MAIN WINDOW ────────────────────────────────────────────────────────────────
root = tk.Tk(); root.title("Spendora Phase 2 — UPI Budget Planner (DAA PBL)")
root.geometry("1400x860"); root.configure(bg="#0d0d0d")

left = tk.Frame(root, bg="#1a1a2e", width=295); left.pack(side="left", fill="y"); left.pack_propagate(False)
tk.Label(left, text="Spendora", font=("Courier New", 20, "bold"), bg="#1a1a2e", fg="#e94560").pack(pady=(12, 0))
tk.Label(left, text="Phase 2  DAA PBL", font=("Courier New", 8), bg="#1a1a2e", fg="#555").pack()
tk.Frame(left, bg="#e94560", height=2).pack(fill="x", padx=12, pady=8)

def lbl(text, color="#aaa", size=8): tk.Label(left, text=text, bg="#1a1a2e", fg=color, font=("Courier New", size)).pack(anchor="w", padx=14)
def inp():
    e = tk.Entry(left, font=("Courier New", 9), bg="#111", fg="white", insertbackground="white", relief="flat", highlightthickness=1, highlightbackground="#333")
    e.pack(padx=14, fill="x", pady=2); return e
def div(): tk.Frame(left, bg="#2a2a3e", height=1).pack(fill="x", padx=12, pady=5)
def section_lbl(text, color="#00ff87"): tk.Label(left, text=text, bg="#1a1a2e", fg=color, font=("Courier New", 9, "bold")).pack(anchor="w", padx=14, pady=(8, 1))

section_lbl("Set UPI Limit", "#00ff87")
lbl("One total limit per UPI ID  (UPI = Primary Key)", "#555", 7)
lbl("UPI ID  e.g. rahul@upi"); limit_upi_entry = inp()
lbl("Total Spending Limit  Rs."); limit_amt_entry = inp()
tk.Button(left, text="Save Limit", command=set_limits, bg="#00ff87", fg="#000", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(padx=14, fill="x", pady=4)
div()

section_lbl("Add Transaction", "#f5a623")
lbl("Wallet Name"); wallet_var = tk.StringVar()
ttk.Combobox(left, textvariable=wallet_var, values=["Paytm", "Google Pay", "PhonePe", "Amazon Pay"], font=("Courier New", 9), state="readonly").pack(padx=14, fill="x", pady=2)
lbl("UPI ID"); txn_upi_entry = inp()
lbl("Amount  Rs."); amount_entry = inp()
lbl("Date  YYYY-MM-DD"); date_entry = inp(); date_entry.insert(0, str(date.today()))
lbl("Phone (optional, auto-links UPI)", "#7ec8e3", 7); phone_link_entry = inp()
tk.Button(left, text="Add Transaction", command=add_transaction, bg="#e94560", fg="white", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(padx=14, fill="x", pady=4)
div()
tk.Button(left, text="Link UPI to Phone", command=link_upi_phone, bg="#0f3460", fg="#00ff87", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(padx=14, fill="x", pady=2)
div()
tk.Button(left, text="Investments / SIP / MF", command=open_investments, bg="#16213e", fg="#f5a623", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(padx=14, fill="x", pady=2)
tk.Button(left, text="Analytics Charts", command=open_analytics, bg="#16213e", fg="#7ec8e3", font=("Courier New", 9, "bold"), relief="flat", cursor="hand2").pack(padx=14, fill="x", pady=2)
div()

row_b = tk.Frame(left, bg="#1a1a2e"); row_b.pack(fill="x", padx=14, pady=2)
for txt, cmd in [("Save", save_data), ("Load", load_data)]:
    tk.Button(row_b, text=txt, command=cmd, bg="#f5a623", fg="#000", font=("Courier New", 8, "bold"), relief="flat", cursor="hand2").pack(side="left", expand=True, fill="x", padx=2)
row_exp = tk.Frame(left, bg="#1a1a2e"); row_exp.pack(fill="x", padx=14, pady=2)
tk.Button(row_exp, text="Export CSV", command=export_csv, bg="#0f3460", fg="#7ec8e3", font=("Courier New", 8, "bold"), relief="flat", cursor="hand2").pack(side="left", expand=True, fill="x", padx=(0,2))
tk.Button(row_exp, text="Export PDF", command=export_pdf, bg="#0f3460", fg="#f5a623", font=("Courier New", 8, "bold"), relief="flat", cursor="hand2").pack(side="left", expand=True, fill="x", padx=(2,0))

center = tk.Frame(root, bg="#0d0d0d"); center.pack(side="left", fill="both", expand=True)
card_row = tk.Frame(center, bg="#0d0d0d"); card_row.pack(fill="x", padx=16, pady=12)
def dash_card(parent, text, bg):
    f = tk.Frame(parent, bg=bg, padx=18, pady=12); f.pack(side="left", expand=True, fill="x", padx=6)
    w = tk.Label(f, text=text, bg=bg, fg="#000", font=("Courier New", 11, "bold"), justify="center"); w.pack(); return w
total_card  = dash_card(card_row, "Total Spent\nRs.0",  "#AEDFF7")
ok_card     = dash_card(card_row, "UPIs OK\n0",          "#ABEBC6")
exc_card    = dash_card(card_row, "Exceeded\n0",         "#F5B7B1")
txn_card    = dash_card(card_row, "Transactions\n0",     "#F9E79F")
phones_card = dash_card(card_row, "Linked Phones\n0",    "#D7BDE2")

daa_bar = tk.Frame(center, bg="#111"); daa_bar.pack(fill="x", padx=14, pady=(0, 4))
tk.Label(daa_bar, text="  DAA Tools:", bg="#111", fg="#555", font=("Courier New", 8)).pack(side="left")
for txt, cmd in [("Sort Low to High", sort_low_to_high), ("Sort High to Low", sort_high_to_low),
                 ("Backtrack Exceeded", backtrack_exceeded), ("Greedy Optimizer", greedy_optimizer), ("DP Allocation", dp_optimal_allocation)]:
    tk.Button(daa_bar, text=txt, command=cmd, bg="#1a1a2e", fg="#00ff87", font=("Courier New", 8, "bold"), relief="flat", padx=8, pady=4, cursor="hand2").pack(side="left", padx=2, pady=4)

search_bar = tk.Frame(center, bg="#0d0d0d"); search_bar.pack(fill="x", padx=14, pady=4)
tk.Label(search_bar, text="Search by UPI:", bg="#0d0d0d", fg="#aaa", font=("Courier New", 9)).pack(side="left")
upi_search_entry = tk.Entry(search_bar, font=("Courier New", 9), width=22, bg="#111", fg="white", insertbackground="white", relief="flat", highlightthickness=1, highlightbackground="#333"); upi_search_entry.pack(side="left", padx=4)
tk.Button(search_bar, text="Search", command=filter_by_upi, bg="#e94560", fg="white", font=("Courier New", 8, "bold"), relief="flat", cursor="hand2").pack(side="left", padx=2)
tk.Button(search_bar, text="Clear", command=clear_search, bg="#444", fg="white", font=("Courier New", 8), relief="flat", cursor="hand2").pack(side="left", padx=2)
tk.Label(search_bar, text="   |   Search by Phone:", bg="#0d0d0d", fg="#7ec8e3", font=("Courier New", 9)).pack(side="left")
phone_search_entry = tk.Entry(search_bar, font=("Courier New", 9), width=14, bg="#111", fg="#7ec8e3", insertbackground="#7ec8e3", relief="flat", highlightthickness=1, highlightbackground="#0f3460"); phone_search_entry.pack(side="left", padx=4)
tk.Button(search_bar, text="Find All UPIs", command=search_by_phone, bg="#0f3460", fg="#7ec8e3", font=("Courier New", 8, "bold"), relief="flat", cursor="hand2").pack(side="left", padx=2)
tk.Button(search_bar, text="Clear", command=clear_phone_search, bg="#333", fg="white", font=("Courier New", 8), relief="flat", cursor="hand2").pack(side="left", padx=2)

tables_frame = tk.Frame(center, bg="#0d0d0d"); tables_frame.pack(fill="both", expand=True, padx=14, pady=6)
style = ttk.Style(); style.theme_use("clam")
style.configure("Treeview", rowheight=26, background="#111", foreground="white", fieldbackground="#111", font=("Courier New", 9))
style.configure("Treeview.Heading", background="#1a1a2e", foreground="#aaa", font=("Courier New", 9, "bold"))
style.map("Treeview", background=[("selected", "#2a2a5e")])
COLS = ("Wallet", "UPI / Phone", "Amount", "Date")

ok_side = tk.Frame(tables_frame, bg="#0d0d0d"); ok_side.pack(side="left", fill="both", expand=True, padx=(0, 5))
ok_lbl = tk.Label(ok_side, text="  OK Transactions  (0)", bg="#163816", fg="#00ff87", font=("Courier New", 10, "bold"), anchor="w", pady=6); ok_lbl.pack(fill="x")
ok_tree = ttk.Treeview(ok_side, columns=COLS, show="headings")
for c in COLS: ok_tree.heading(c, text=c); ok_tree.column(c, width=135)
ok_sb = ttk.Scrollbar(ok_side, orient="vertical", command=ok_tree.yview); ok_tree.configure(yscrollcommand=ok_sb.set)
ok_tree.pack(side="left", fill="both", expand=True); ok_sb.pack(side="right", fill="y")

exc_side = tk.Frame(tables_frame, bg="#0d0d0d"); exc_side.pack(side="left", fill="both", expand=True, padx=(5, 0))
exc_lbl = tk.Label(exc_side, text="  Exceeded Transactions  (0)", bg="#3a1010", fg="#ff4d4d", font=("Courier New", 10, "bold"), anchor="w", pady=6); exc_lbl.pack(fill="x")
exc_tree = ttk.Treeview(exc_side, columns=COLS, show="headings")
for c in COLS: exc_tree.heading(c, text=c); exc_tree.column(c, width=135)
exc_sb = ttk.Scrollbar(exc_side, orient="vertical", command=exc_tree.yview); exc_tree.configure(yscrollcommand=exc_sb.set)
exc_tree.pack(side="left", fill="both", expand=True); exc_sb.pack(side="right", fill="y")

status_label = tk.Label(center, text="Welcome to Spendora Phase 2", bg="#1a1a2e", fg="#00ffae", font=("Courier New", 9), anchor="w", padx=10)
status_label.pack(fill="x", side="bottom", pady=2)

root.mainloop()
