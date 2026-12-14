.PHONY: demo scan serve grafico testes ajuda

demo:
	PYTHONDONTWRITEBYTECODE=1 ./bin/ara425 demo

scan:
	PYTHONDONTWRITEBYTECODE=1 ./bin/ara425 scan $(PASTA)

serve:
	PYTHONDONTWRITEBYTECODE=1 ./bin/ara425 serve

grafico:
	PYTHONDONTWRITEBYTECODE=1 ./bin/ara425 grafico

testes:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

ajuda:
	./bin/ara425 help
