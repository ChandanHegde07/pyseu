def divide(a, b):
    return a / b

try:
    result = divide(10, 0)
except ZeroDivisionError:
    result = "error"
print(result)
