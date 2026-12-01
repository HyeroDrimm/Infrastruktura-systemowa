# Infrastruktura Systemowa - projekt

## Opis projektu

Projekt pokazuje komunikację dwóch kontenerów Docker uruchamianych jednym plikiem Docker Compose. Kontenery wymieniają się wiadomościami w formie prostego handshake'u. Każdy kontener jest dostępny w przeglądarce pod innym adresem localhost.

## Skład projektu

- Kontener A - inicjator, wysyła zapytanie do kontenera B
- Kontener B - odbiorca, odpowiada na zapytanie kontenera A
- docker-compose.yaml - uruchamia oba kontenery i tworzy sieć między nimi

## Architektura

```
Kontener A (localhost:8081)
        |
   sieć Docker
        |
Kontener B (localhost:8082)
```

Kontenery komunikują się przez sieć Docker utworzoną przez Compose. Kontener A łączy się z kontenerem B po nazwie usługi zdefiniowanej w pliku docker-compose.yaml. Porty 8081 i 8082 są przykładowe i można je zmienić w konfiguracji.

## Przebieg komunikacji

1. Kontener A wysyła do kontenera B zapytanie "Czy istniejesz?"
2. Kontener B odbiera zapytanie i odsyła odpowiedź "Tak, istnieję!"
3. Kontener A po otrzymaniu odpowiedzi wyświetla komunikat "Świetnie!"

## Co widać w kontenerach

### Kontener A - http://localhost:8081

Widoczna jest wiadomość wysłana do kontenera B, odpowiedź otrzymana od kontenera B oraz komunikat "Świetnie!".

```
[A] Wysłano do B: Czy istniejesz?
[A] Odebrano od B: Tak, istnieję!
[A] Świetnie!
```

### Kontener B - http://localhost:8082

Widoczne jest zapytanie nadesłane przez kontener A oraz odpowiedź wysłana do kontenera A.

```
[B] Odebrano od A: Czy istniejesz?
[B] Wysłano do A: Tak, istnieję!
```

## Uruchomienie

W katalogu z plikiem docker-compose.yaml należy wykonać polecenie:

```
docker compose up --build
```

Następnie w przeglądarce otworzyć adresy:

- Kontener A - http://localhost:8081
- Kontener B - http://localhost:8082

## Podsumowanie

Projekt pokazuje uruchamianie kilku kontenerów jednym plikiem Docker Compose, komunikację między nimi w sieci Docker z użyciem nazw usług oraz wystawienie każdego kontenera pod osobnym adresem localhost.
