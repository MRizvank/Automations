# Simple calculator functions
import sys

def add(x, y):
    return x + y

def subtract(x, y):
    return x - y

def multiply(x, y):
    return x * y

def divide(x, y):
    if y == 0:
        return 'Error! Division by zero.'
    else:
        return x / y

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print('Usage: python calculator.py <operation> <operands>')
    else:
        operation = sys.argv[1]
        operands = map(float, sys.argv[2].split(','))
        result = None
        if operation == 'add':
            result = add(*operands)
        elif operation == 'subtract':
            result = subtract(*operands)
        elif operation == 'multiply':
            result = multiply(*operands)
        elif operation == 'divide':
            result = divide(*operands[0], operands[1])
        print(result)