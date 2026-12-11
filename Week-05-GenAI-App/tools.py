import ast
import json
import operator
from datetime import datetime

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _evaluate(node):
   
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("Exponent too large")
        return OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ValueError("Unsupported expression")


def calculator(expression: str) -> str:
    try:
        tree = ast.parse(expression, mode="eval")
        return str(_evaluate(tree.body))
    except ZeroDivisionError:
        return "Error: division by zero"
    except Exception as e:
        return f"Error: could not evaluate '{expression}' ({e})"


# ---------- Tool 2: lookup over a small dictionary (Orders) ----------
ORDERS = {
    "1001": {"item": "Laptop", "price": 899.99, "status": "shipped", "eta": "2026-12-15"},
    "1002": {"item": "Headphones", "price": 59.50, "status": "processing", "eta": "2026-12-20"},
    "1003": {"item": "Keyboard", "price": 120.00, "status": "delivered", "eta": "2026-12-01"},
    "1004": {"item": "Mouse", "price": 25.00, "status": "shipped", "eta": "2026-12-10"},
    "1005": {"item": "Speakers", "price": 140.00, "status": "delivered", "eta": "2026-12-04"},
}


def lookup_order(order_status: str) -> str:
    orders = [order for order in ORDERS.values() if order["status"] == order_status]
    if not orders:
        return f"No orders found with status '{order_status}'. Valid statuses: {', '.join(set(order['status'] for order in ORDERS.values()))}"
    return json.dumps(orders)


# ---------- Tool 3: current date and time ----------
def get_current_datetime() -> str:
    return datetime.now().strftime("%A, %d %B %Y, %H:%M")



TOOL_FUNCTIONS = {
    "calculator": calculator,
    "lookup_order": lookup_order,
    "get_current_datetime": get_current_datetime,
}

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Evaluate an arithmetic expression. Use it for any math instead of calculating yourself. Supports + - * / ** % and parentheses.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "The expression, for example '(12 + 3) * 4'",
                    }
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_order",
            "description": "Look up customer orders by their status. Returns item, price, status and estimated delivery date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_status": {
                        "type": "string",
                        "description": "The order status to filter by, for example 'shipped'",
                    }
                },
                "required": ["order_status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_datetime",
            "description": "Get the current local date and time. Use it when the user asks about today's date or the time.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


if __name__ == "__main__":
    print(calculator("23 * 47 + 12"))      
    print(calculator("2 ** 10"))           
    print(calculator("10 / 0"))            
    print(calculator("Welcom to GenAI App"))
    print(lookup_order("1001"))
    print(lookup_order("9999"))
    print(get_current_datetime())