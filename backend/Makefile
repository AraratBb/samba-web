# Makefile for Samba-Web project

.PHONY: help ruff ruff-fix black install-dev

help:
	@echo "Available commands:"
	@echo "  make help      - Show this help message"
	@echo "  make ruff      - Run ruff to check code"
	@echo "  make ruff-fix  - Run ruff to fix issues automatically"
	@echo "  make black     - Run black to format code"
	@echo "  make install-dev - Install development dependencies"

# Run ruff to check code
ruff:
	uvx ruff check .

# Run ruff to fix issues automatically
ruff-fix:
	uvx ruff check --fix .

# Run black to format code
black:
	uvx black .