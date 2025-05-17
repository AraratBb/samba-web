# Makefile for Samba-Web project

.PHONY: help ruff black

help:
	@echo "Available commands:"
	@echo "  make help      - Show this help message"
	@echo "  make ruff      - Run ruff to check code"
	@echo "  make black     - Run black to format code"

# Run ruff to fix issues automatically
ruff:
	uvx ruff check --fix .

# Run black to format code
black:
	uvx black .
