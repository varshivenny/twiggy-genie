# Twiggy Genie
1. `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. `uvicorn app.main:app --host 0.0.0.0 --port 8000`
3. Test token: `curl -X POST http://127.0.0.1:8000/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanuts"],"city":"Chennai","budget":500}'`
4. Evals: `python evals/run_evals.py`