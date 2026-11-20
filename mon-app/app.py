from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return "Bienvenue dans notre boutique de produits artisanaux !"

@app.route("/api/info")
def info():
    return jsonify(projet="Cloud PME e-business", service="mon-app", statut="en fonctionnement")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
