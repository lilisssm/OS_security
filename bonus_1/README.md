# Модификация утилиты genhtml

## Установка зависимостей (Ubuntu)

```bash
sudo apt update
sudo apt install clang llvm libclang-rt-dev binutils lcov python3 faketime
```

## Сборка и запуск

```bash
chmod +x genhtml run.sh
bash run.sh
```

## Тестирование

Для тестирования используются:
- Gumbo Parser — модуль обработки ASCII-строк.
- xxHash — реализация алгоритма XXH32.

Для каждого проекта выполняются три запуска, включая повтор первого теста для проверки отсутствия повторного подсчёта блоков.

## Результаты

Результаты каждого запуска сохраняются в каталоге results/run-*/.

Для каждого проекта формируются:
- coverage.info — стандартное покрытие LCOV;
- bb_coverage.json — покрытие базовых блоков;
- original/ — отчёт оригинальной утилиты;
- compat/ — отчёт модифицированной утилиты без дополнительной опции;
- html/ — отчёт с метрикой Basic Block Coverage.

HTML-отчёты формируются в каталогах:
- results/run-*/gumbo/html/index.html
- results/run-*/xxhash/html/index.html