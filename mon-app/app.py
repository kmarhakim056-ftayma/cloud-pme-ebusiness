from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return "<h1>Bonjour depuis mon premier conteneur Docker !</h1><p>PME artisanale tunisienne - Mini-projet Cloud Computing</p>"

@app.route("/api/info")
def info():
    return jsonify(projet="Cloud PME e-business", service="mon-app", statut="en fonctionnement")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)