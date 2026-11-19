import os

from flask import Flask, jsonify, render_template, request

from .logic import MENU, STATUSES, CANCELLED, OrderError, OrderStore, calculate


def create_app():
    app = Flask(__name__)
    app.json.ensure_ascii = False
    store = OrderStore()
    version = os.getenv("APP_VERSION", "dev")

    @app.get("/health")
    def health():
        return jsonify(status="ok", version=version)

    @app.get("/")
    def index():
        return render_template("index.html", menu=MENU.values(), version=version)

    @app.get("/api/menu")
    def menu():
        return jsonify(list(MENU.values()))

    @app.post("/api/quote")
    def quote():
        data = request.get_json(silent=True) or {}
        try:
            return jsonify(calculate(data.get("items"), data.get("coupon")))
        except OrderError as e:
            return jsonify(error=str(e)), 400

    @app.post("/api/orders")
    def create_order():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="JSON kell"), 400
        try:
            order = store.create(data.get("customer"), data.get("address"),
                                 data.get("items"), data.get("coupon"))
        except OrderError as e:
            return jsonify(error=str(e)), 400
        return jsonify(order.to_dict()), 201

    @app.get("/api/orders")
    def list_orders():
        return jsonify([o.to_dict() for o in store.all()])

    @app.get("/api/orders/<int:order_id>")
    def get_order(order_id):
        order = store.get(order_id)
        if order is None:
            return jsonify(error="Nincs ilyen rendelés"), 404
        return jsonify(order.to_dict())

    @app.patch("/api/orders/<int:order_id>/status")
    def update_status(order_id):
        data = request.get_json(silent=True) or {}
        try:
            order = store.set_status(order_id, data.get("status"))
        except KeyError:
            return jsonify(error="Nincs ilyen rendelés"), 404
        except OrderError as e:
            return jsonify(error=str(e), allowed=STATUSES + [CANCELLED]), 409
        return jsonify(order.to_dict())

    return app
