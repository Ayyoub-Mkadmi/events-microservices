"""Read-only masked viewer for this project's generated Sonar operator password."""
import tkinter as tk
import quality_sonar as quality
def main():
    credentials=quality.credentials()
    root=tk.Tk();root.title("Agora — accès local SonarQube");root.geometry("580x180")
    tk.Label(root,text="SonarQube local : http://127.0.0.1:19000 — utilisateur admin").pack(pady=10)
    value=tk.Entry(root,show="*",width=60);value.insert(0,credentials["password"]);value.configure(state="readonly");value.pack(padx=18,pady=8)
    def toggle():value.configure(show="" if value.cget("show") else "*")
    tk.Button(root,text="Afficher / masquer",command=toggle).pack()
    tk.Label(root,text="Mot de passe protégé par DPAPI ; aucune valeur écrite dans les logs.").pack(pady=8)
    root.mainloop()
if __name__=="__main__":main()

