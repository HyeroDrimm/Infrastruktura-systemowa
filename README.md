# Infrastruktura Systemowa - projekt

## Opis projektu

Projekt składa się z trzech kontenerów Docker - sender, firewall i receiver - uruchamianych jednym plikiem Docker Compose. Użytkownik wpisuje wiadomość na stronie nadawcy (sender). Wiadomość trafia do filtra (firewall), który zamienia zakazane słowa na gwiazdki. Odfiltrowana wiadomość trafia do odbiorcy (receiver) i jest widoczna na jego stronie. Wszystkie wiadomości są zapisywane w bazie Redis.

Usługi sender, firewall i receiver są napisane w Pythonie z użyciem biblioteki Flask.

## Skład projektu

- sender.py - strona nadawcy z polem do wpisania wiadomości i listą wysłanych wiadomości
- firewall.py - filtruje wiadomości, zapisuje historię filtrowania i pokazuje ją na swojej stronie
- receiver.py - strona odbiorcy z listą odebranych wiadomości
- Dockerfile - jeden obraz dla usług sender, firewall i receiver
- requirements.txt - biblioteki Pythona: flask, redis, requests
- docker-compose.yml - uruchamia wszystkie kontenery i tworzy sieć między nimi

Historia wiadomości jest przechowywana w bazie danych Redis uruchamianej z oficjalnego obrazu.

## Architektura

```
sender (localhost:5000)
        |
firewall (localhost:5001)
        |
receiver (localhost:5002)

sender, firewall, receiver
        |
redis (tylko sieć Docker)
```

Kontenery komunikują się przez sieć Docker utworzoną przez Compose. Usługi wskazują się nawzajem po nazwach z pliku docker-compose.yml, a nie po adresach IP.

- sender wysyła wiadomości na adres http://firewall:5001
- firewall przekazuje wiadomości na adres http://receiver:5002
- wszystkie trzy usługi łączą się z bazą pod nazwą redis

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

### Baza danych Redis

Usługa pomocnicza uruchamiana z oficjalnego obrazu redis:7-alpine. Przechowuje trzy listy:

- sent - wiadomości wysłane przez sendera
- firewall - historia filtrowania
- received - wiadomości odebrane przez receivera

Strony wszystkich trzech usług odświeżają się automatycznie co sekundę.

## Przebieg komunikacji

1. Użytkownik wpisuje wiadomość na stronie sender i klika Send
2. Sender wysyła wiadomość do firewalla
3. Firewall zamienia zakazane słowa na gwiazdki
4. Firewall przekazuje odfiltrowaną wiadomość do receivera
5. Firewall zapisuje wiadomość wraz z listą zamienionych słów
6. Receiver zapisuje i wyświetla odebraną wiadomość
7. Sender zapisuje wiadomość ze statusem dostarczenia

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

Zakazane słowa ustawia zmienna środowiskowa BANNED_WORDS w sekcji environment usługi firewall w pliku docker-compose.yml. Słowa oddziela się przecinkami.

```
BANNED_WORDS: "idiot,stupid,damn,hate"
```

Zmiana tej zmiennej zmienia działanie filtra bez przebudowy obrazu. Wystarczy ponownie uruchomić kontenery.

Dockerfile korzysta z oficjalnego obrazu python:3.12-slim. Biblioteki instalowane są z opcją --no-cache-dir, żeby nie powiększać obrazu. Zmienna PYTHONUNBUFFERED=1 sprawia, że logi usług są widoczne od razu w docker compose logs.

Usługi sender, firewall i receiver są budowane z tego samego Dockerfile, a różnią się poleceniem uruchomienia ustawionym w sekcji command.

## Zależności między usługami

- receiver uruchamia się po redisie
- firewall uruchamia się po redisie i receiverze
- sender uruchamia się po redisie i firewallu

## Uruchomienie

Na czystym środowisku należy wykonać polecenia:

```
git clone https://github.com/HyeroDrimm/Infrastruktura-systemowa.git
cd .../Infrastruktura-systemowa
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
