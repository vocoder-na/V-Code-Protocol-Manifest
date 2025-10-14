import ast
import hashlib
import sys
import os

# 1. ВИЗНАЧТЕ КОРЕНЕВУ ПАПКУ КОДУ
# Припускаємо, що корінь проекту знаходиться на 2 рівні вище (./../) від поточного скрипта
# Але для CI/CD ми будемо просто сканувати поточну робочу директорію.
CODE_PATH = "."  
HASH_ALGORITHM = "sha256"

def canonicalize_ast(node):
    """
    Рекурсивно перетворює вузол AST на канонічну (стандартизовану) форму.
    Це ігнорує такі атрибути, як номери рядків (lineno), 
    які змінюються при "некритичних" перестановках.
    """
    if isinstance(node, ast.AST):
        # Перетворюємо вузол на кортеж (tuple) його типу та канонічних дочірніх вузлів
        fields = [canonicalize_ast(getattr(node, name)) for name in node._fields]
        return (type(node).__name__,) + tuple(fields)
    elif isinstance(node, list):
        return tuple(canonicalize_ast(item) for item in node)
    return node

def generate_semantic_hash(file_content):
    """
    Генерує хеш на основі AST коду, що є імунним до змін пробілів/коментарів.
    """
    try:
        # 1. Парсинг коду в AST
        tree = ast.parse(file_content)
        
        # 2. Канонічна форма: усуваємо некритичні атрибути
        canonical_form = canonicalize_ast(tree)
        
        # 3. Серіалізуємо та хешуємо
        # Використовуємо str() для отримання послідовної репрезентації
        serialized_data = str(canonical_form).encode('utf-8')
        
        return hashlib.new(HASH_ALGORITHM, serialized_data).hexdigest()
    except Exception as e:
        print(f"Error parsing file: {e}", file=sys.stderr)
        return None

def main():
    """
    Обчислює єдиний Semantic Hash для всіх файлів Python у KERNEL-структурі.
    """
    total_hash_data = []
    
    # Рекурсивно скануємо всі файли Python у CODE_PATH
    for root, _, files in os.walk(CODE_PATH):
        for file_name in files:
            if file_name.endswith(".py"):
                file_path = os.path.join(root, file_name)
                
                # Ігноруємо сам скрипт хешування, щоб уникнути циклічної залежності
                if file_path == os.path.join(CODE_PATH, 'tools', 'semantic_hasher.py'):
                    continue
                
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Генеруємо хеш для кожного окремого файлу
                file_semantic_hash = generate_semantic_hash(content)
                
                if file_semantic_hash:
                    # Додаємо хеш файлу та його шлях до загальної суми
                    total_hash_data.append(f"{file_path}:{file_semantic_hash}")

    # Фінальний хеш - це хеш всіх хешів (Merkle Tree концепція)
    final_serialized_data = "\n".join(sorted(total_hash_data)).encode('utf-8')
    final_semantic_hash = hashlib.new(HASH_ALGORITHM, final_serialized_data).hexdigest()

    # Виводимо фінальний хеш. GitHub Actions захопить цей вивід.
    print(final_semantic_hash)
    
if __name__ == "__main__":
    main()
