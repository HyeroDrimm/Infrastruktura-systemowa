# Infrastruktura Systemowa - projekt

## Opis projektu

Projekt składa się z czterech kontenerów Docker (sender, firewall, receiver i redis) uruchamianych jednym plikiem Docker Compose. Użytkownik wpisuje wiadomość na stronie nadawcy (sender). Wiadomość trafia do filtra (firewall), który zamienia zakazane słowa na gwiazdki. Odfiltrowana wiadomość trafia do odbiorcy (receiver) i jest widoczna na jego stronie. Historia wiadomości wszystkich usług jest zapisywana w bazie danych Redis.

Usługi sender, firewall i receiver są napisane w Pythonie z użyciem biblioteki Flask.

## Skład projektu

Kontenery:

- sender - strona nadawcy z polem do wpisania wiadomości i listą wysłanych wiadomości
- firewall - filtruje wiadomości, zapisuje historię filtrowania i pokazuje ją na swojej stronie
- receiver - strona odbiorcy z listą odebranych wiadomości
- redis - baza danych przechowująca historię wiadomości wszystkich usług

Pliki:

- sender.py, firewall.py, receiver.py - kod usług
- Dockerfile - jeden obraz dla usług sender, firewall i receiver
- requirements.txt - biblioteki Pythona: flask, redis, requests
- docker-compose.yml - uruchamia wszystkie kontenery i tworzy sieć między nimi
- architektura.png - diagram architektury

## Obrazy w Docker Hub

Obrazy usług są dostępne w Docker Hub z tagiem 20261208:

- sender - https://hub.docker.com/repository/docker/hyerodrimm/sender/general
- firewall - https://hub.docker.com/repository/docker/hyerodrimm/firewall/general
- receiver - https://hub.docker.com/repository/docker/hyerodrimm/receiver/general

## Architektura

![Diagram architektury](architektura.png)

Wszystkie cztery kontenery działają w jednej sieci Docker utworzonej przez Compose. Usługi wskazują się nawzajem po nazwach z pliku docker-compose.yml, a nie po adresach IP.

Relacje między kontenerami:

- sender wysyła wiadomości do firewalla na adres http://firewall:5001/filter
- firewall przekazuje odfiltrowane wiadomości do receivera na adres http://receiver:5002/receive
- sender, firewall i receiver zapisują swoje dane w kontenerze redis, każda usługa na osobnej liście
- redis nie łączy się z nikim sam, tylko odpowiada na zapytania pozostałych usług

Porty:

- 5000 - strona nadawcy, udostępniona na hoście
- 5001 - strona firewalla, udostępniona na hoście
- 5002 - strona odbiorcy, udostępniona na hoście
- 6379 - port Redisa, dostępny tylko wewnątrz sieci Docker

## Opis komponentów

### sender

Wyświetla formularz do wysłania wiadomości i listę wysłanych wiadomości. Każda wiadomość dostaje godzinę wysłania i status:

- delivered - wiadomość dotarła do odbiorcy
- firewall ok, receiver down - firewall odebrał wiadomość, ale odbiorca nie odpowiada
- firewall down - firewall nie odpowiada

Adresy:

- / - strona nadawcy
- /send - przyjmuje nową wiadomość i wysyła ją do firewalla
- /history - zwraca listę wysłanych wiadomości

### firewall

Odbiera wiadomość od sendera, zamienia zakazane słowa na gwiazdki i przekazuje wynik do receivera. Każdą wiadomość zapisuje w Redisie wraz z informacją, które słowa zostały zamienione. Na swojej stronie pokazuje listę zakazanych słów i historię filtrowania.

Adresy:

- / - strona firewalla
- /filter - przyjmuje wiadomość do odfiltrowania
- /history - zwraca historię filtrowania

### receiver

Odbiera odfiltrowane wiadomości od firewalla, zapisuje je w Redisie i wyświetla na swojej stronie.

Adresy:

- / - strona odbiorcy
- /receive - przyjmuje wiadomość od firewalla
- /history - zwraca listę odebranych wiadomości

### redis

Kontener z oficjalnego obrazu redis:7-alpine. Przechowuje trzy listy:

- sent - wiadomości wysłane przez sendera
- firewall - historia filtrowania
- received - wiadomości odebrane przez receivera

Strony usług sender, firewall i receiver odświeżają się automatycznie co sekundę.

## Struktura pliku docker-compose.yml

```
services:
  redis:
    image: redis:7-alpine

  sender:
    build: .
    image: hyerodrimm/sender:20261208
    command: python sender.py
    ports:
      - "5000:5000"
    depends_on:
      - redis
      - firewall

  firewall:
    build: .
    image: hyerodrimm/firewall:20261208
    command: python firewall.py
    ports:
      - "5001:5001"
    environment:
      BANNED_WORDS: "idiot,stupid,damn,hate"
    depends_on:
      - redis
      - receiver

  receiver:
    build: .
    image: hyerodrimm/receiver:20261208
    command: python receiver.py
    ports:
      - "5002:5002"
    depends_on:
      - redis
```

Znaczenie poszczególnych elementów:

- services - lista usług, czyli kontenerów do uruchomienia. Nazwa usługi (redis, sender, firewall, receiver) jest jednocześnie nazwą, pod którą kontener jest widoczny w sieci Docker.
- image - nazwa i tag obrazu. Redis ma tylko image, więc jego gotowy obraz jest pobierany z Docker Hub. Usługi sender, firewall i receiver mają image razem z build, więc zbudowany obraz dostaje nazwę hyerodrimm/NAZWA:20261208, pod którą jest wysyłany do Docker Hub.
- build: . - obraz jest budowany z pliku Dockerfile w bieżącym katalogu. Kropka oznacza katalog, w którym leży docker-compose.yml.
- command - polecenie uruchamiane w kontenerze po starcie. Szczegóły w następnym rozdziale.
- ports - przekierowanie portów w formacie "port_na_hoście:port_w_kontenerze". Na przykład "5000:5000" oznacza, że adres localhost:5000 na komputerze prowadzi do portu 5000 w kontenerze sender. Redis nie ma sekcji ports, więc jest dostępny tylko dla innych kontenerów.
- environment - zmienne środowiskowe przekazywane do kontenera. Firewall odczytuje z nich listę zakazanych słów.
- depends_on - kolejność uruchamiania. Usługa startuje dopiero po uruchomieniu usług z tej listy. Compose nie czeka przy tym, aż usługa będzie gotowa do pracy, tylko aż jej kontener wystartuje.

Wynikająca z tego kolejność uruchamiania:

1. redis
2. receiver
3. firewall
4. sender

Compose automatycznie tworzy sieć dla projektu i podłącza do niej wszystkie usługi. Dlatego w kodzie wystarczy wpisać nazwę usługi, np. http://firewall:5001, a Docker sam zamieni ją na adres właściwego kontenera.

## Jak działa command

Plik Dockerfile buduje jeden obraz, który zawiera Pythona, biblioteki z requirements.txt i wszystkie trzy skrypty:

```
FROM python:3.12-slim

WORKDIR /code
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
```

- FROM - obraz bazowy z Pythonem
- WORKDIR /code - katalog roboczy, do którego trafiają pliki projektu
- ENV PYTHONUNBUFFERED=1 - logi są wypisywane od razu, więc widać je w docker compose logs
- COPY requirements.txt i RUN pip install - instalacja bibliotek, z opcją --no-cache-dir, żeby nie powiększać obrazu
- COPY . . - skopiowanie kodu projektu do katalogu /code

Dockerfile nie zawiera polecenia CMD, więc sam obraz nie wie, który skrypt ma uruchomić. Tę informację podaje dopiero command w docker-compose.yml.

Działanie command krok po kroku na przykładzie usługi sender:

1. Compose tworzy kontener z obrazu zbudowanego z Dockerfile
2. Domyślne polecenie obrazu zostaje zastąpione wartością command
3. W katalogu /code uruchamia się polecenie python sender.py
4. Skrypt uruchamia serwer Flask na porcie 5000 (app.run w ostatniej linii pliku)
5. Kontener działa tak długo, jak działa ten skrypt. Jeśli skrypt się zakończy lub ulegnie awarii, kontener się zatrzyma

Dzięki temu jeden Dockerfile obsługuje trzy różne usługi:

- sender uruchamia python sender.py
- firewall uruchamia python firewall.py
- receiver uruchamia python receiver.py

Bez command kontener uruchomiłby domyślne polecenie obrazu python:3.12-slim, czyli sam interpreter Pythona, i od razu by się zakończył.

Port w app.run w każdym skrypcie musi się zgadzać z portem kontenera w sekcji ports.

Polecenie uruchomione w każdym kontenerze widać w kolumnie COMMAND po wpisaniu:

```
docker compose ps
```

## Przebieg komunikacji

1. Użytkownik wpisuje wiadomość na stronie sender i klika Send
2. Sender wysyła wiadomość do firewalla
3. Firewall zamienia zakazane słowa na gwiazdki
4. Firewall przekazuje odfiltrowaną wiadomość do receivera
5. Firewall zapisuje wiadomość w Redisie wraz z listą zamienionych słów
6. Receiver zapisuje wiadomość w Redisie i wyświetla ją na swojej stronie
7. Sender zapisuje wiadomość w Redisie ze statusem dostarczenia

## Zasady filtrowania

Firewall zamienia tylko całe słowa. Każda litera zakazanego słowa jest zamieniana na gwiazdkę, więc długość słowa się nie zmienia. Wielkość liter nie ma znaczenia.

Przykład dla zakazanego słowa "hate":

```
Wysłano:    I hate this hateful day
Po filtrze: I **** this hateful day
```

Słowo "hateful" nie zostało zamienione, bo nie jest całym zakazanym słowem.

Przykładowy wpis zapisany przez firewall:

```
{
  "time": "18:05:12",
  "original": "I hate this hateful day",
  "filtered": "I **** this hateful day",
  "replaced": ["hate"],
  "delivered": true
}
```

## Konfiguracja

Zakazane słowa ustawia zmienna środowiskowa BANNED_WORDS w sekcji environment usługi firewall. Słowa oddziela się przecinkami.

```
BANNED_WORDS: "idiot,stupid,damn,hate"
```

Zmiana tej zmiennej zmienia działanie filtra bez przebudowy obrazu. Wystarczy ponownie uruchomić kontenery.

## Uruchomienie

Na czystym środowisku należy wykonać polecenia:

```
git clone https://github.com/LOGIN/NAZWA-REPO.git
cd NAZWA-REPO
docker compose up --build
```

Następnie w przeglądarce otworzyć adresy:

- sender - http://localhost:5000
- firewall - http://localhost:5001
- receiver - http://localhost:5002

## Weryfikacja

1. Sprawdzić, czy wszystkie kontenery działają

```
docker compose ps
```

2. Wysłać na stronie sender wiadomość z zakazanym słowem, np. I hate this hateful day
3. Sprawdzić, czy na stronie sender wiadomość ma status delivered
4. Sprawdzić, czy na stronie receiver słowo hate zostało zamienione na gwiazdki
5. Sprawdzić, czy na stronie firewall widać oryginalną treść, treść po filtrze i zamienione słowo
6. Sprawdzić logi firewalla

```
docker compose logs firewall
```

7. Sprawdzić zapis w bazie Redis

```
docker compose exec redis redis-cli LRANGE firewall 0 -1
```

8. Zatrzymać receivera i wysłać kolejną wiadomość

```
docker compose stop receiver
```

Na stronie sender wiadomość powinna dostać status firewall ok, receiver down.

## Trwałość danych

Historia wiadomości jest przechowywana w bazie Redis.

1. Wysłać kilka wiadomości
2. Uruchomić ponownie kontenery

```
docker compose restart
```

3. Sprawdzić, czy historia na stronach sender, firewall i receiver nadal zawiera wcześniejsze wiadomości
