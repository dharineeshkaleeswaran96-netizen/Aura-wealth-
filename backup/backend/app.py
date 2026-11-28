"""Flask application factory: JSON API + serves the frontend."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from flask import Flask, abort, jsonify, request, send_from_directory

from backend import config
from backend.services import calculators, finance, fx, portfolio
from backend.services.calculators import InputError
from backend.services.validation import validate_financials
from backend.store import JsonStore


def create_app(data_dir=None, fx_live=None) -> Flask:
    app = Flask(__name__)
    store = JsonStore(data_dir or config.DATA_DIR)
    live = config.FX_LIVE if fx_live is None else fx_live

    def json_body():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            raise InputError({"_body": "Request body must be a JSON object."})
        return payload

    def build_dashboard():
        return finance.build_dashboard(
            profile=store.read("business.json"),
            history=store.read("history.json"),
            roadmap=store.read("roadmap.json"),
            categories=config.CATEGORIES,
        )

    @app.errorhandler(InputError)
    def handle_input_error(err):
        return jsonify({"error": "Please correct the highlighted fields.", "errors": err.errors}), 400

    @app.errorhandler(404)
    def not_found(err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Not found"}), 404
        return err

    # ----- health & dashboard -----
    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/dashboard")
    def dashboard():
        return jsonify(build_dashboard())

    @app.post("/api/diagnostic")
    def run_diagnostic():
        updates, errors = validate_financials(json_body(), config.CATEGORIES)
        if errors:
            raise InputError(errors)
        profile = store.read("business.json")
        profile.update(updates)
        profile["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        store.write("business.json", profile)
        return jsonify(build_dashboard())

    # ----- calculators -----
    @app.get("/api/calc/inflation-rates")
    def inflation_rates():
        return jsonify(store.read("inflation_rates.json"))

    @app.post("/api/calc/inflation")
    def inflation():
        countries = store.read("inflation_rates.json")["countries"]
        return jsonify(calculators.inflation_projection(json_body(), countries))

    @app.post("/api/calc/sip")
    def sip():
        return jsonify(calculators.sip_projection(json_body()))

    # ----- currency -----
    @app.get("/api/fx/currencies")
    def fx_currencies():
        data = fx.get_rates(store, live=live)
        return jsonify({
            "currencies": [{"code": c, "name": n} for c, n in data["currencies"].items()],
            "source": data["source"],
            "as_of": data["as_of"],
        })

    @app.get("/api/fx/rates")
    def fx_rates():
        data = fx.get_rates(store, live=live)
        return jsonify(fx.rates_against(data, (request.args.get("base") or "USD").upper()))

    @app.get("/api/fx/convert")
    def fx_convert():
        errors = {}
        amount = calculators.parse_number(request.args, "amount", "Amount", errors,
                                          minimum=0, maximum=1e12)
        if errors:
            raise InputError(errors)
        src = (request.args.get("from") or "").upper()
        dst = (request.args.get("to") or "").upper()
        data = fx.get_rates(store, live=live)
        return jsonify(fx.convert(amount, src, dst, data))

    # ----- investments -----
    @app.get("/api/investments")
    def investments_list():
        return jsonify(portfolio.summarise(store.read("portfolio.json")))

    @app.post("/api/investments")
    def investments_add():
        clean, errors = portfolio.validate_holding(json_body())
        if errors:
            raise InputError(errors)
        holdings = store.read("portfolio.json")
        clean["id"] = uuid.uuid4().hex[:8]
        holdings.append(clean)
        store.write("portfolio.json", holdings)
        return jsonify(portfolio.summarise(holdings)), 201

    @app.patch("/api/investments/<hid>/price")
    def investments_price(hid):
        errors = {}
        price = calculators.parse_number(json_body(), "current_price", "Current price",
                                         errors, minimum=0)
        if errors:
            raise InputError(errors)
        holdings = store.read("portfolio.json")
        match = next((h for h in holdings if h["id"] == hid), None)
        if match is None:
            abort(404)
        match["current_price"] = round(price, 2)
        store.write("portfolio.json", holdings)
        return jsonify(portfolio.summarise(holdings))

    @app.delete("/api/investments/<hid>")
    def investments_delete(hid):
        holdings = store.read("portfolio.json")
        remaining = [h for h in holdings if h["id"] != hid]
        if len(remaining) == len(holdings):
            abort(404)
        store.write("portfolio.json", remaining)
        return jsonify(portfolio.summarise(remaining))

    # ----- frontend -----
    @app.get("/")
    def index():
        return send_from_directory(config.FRONTEND_DIR, "index.html")

    @app.get("/<path:filename>")
    def static_files(filename):
        if filename.startswith("api/"):
            abort(404)
        return send_from_directory(config.FRONTEND_DIR, filename)

    return app
