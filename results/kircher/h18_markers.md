# H18: маркеры Currier на полном корпусе (02.01.2027)

Фолио: A 114, B 83; токенов: A 11619, B 24065

## П1. Окончание -edy (клейм: строгий B-маркер, пассивный глагол)

  A: 23 токенов, 0.20%
  B: 4076 токенов, 16.94%
**A 0.20% (<1%) ∧ B 16.94% (≥10%): ВЫПОЛНЕН**

## П2. chol/shol (клейм: A-маркеры)

  A: 394 токенов, 3.39%
  B: 157 токенов, 0.65%
**B 0.65% (<0.5%) ∧ A 3.39% (≥2%): ОПРОВЕРГНУТ**

## П3. Начало qo- (клейм: тематический, есть в A вне f1r)

  A: 1083 токенов, 9.32%
  B: 4107 токенов, 17.07%
  f1r: 0/215 = 0.00%
**A 9.32% (≥3%) ∧ B > A: ВЫПОЛНЕН**

## П4. daiin — не терминатор

  daiin: 128/811 line-final = 15.8%
  базовая доля final-позиций: 13.0%
**15.8% < 1.5×13.0%: ВЫПОЛНЕН**

## П5. -edy как морфологический класс (последействие)

  -edy: средний KL(stem||class) = 0.38 бит по 39 стемам (n≥15)
  -ody (контроль): 0.47 бит по 10 стемам
**-edy < 1.5 бит: ВЫПОЛНЕН**

## П6. qokedy — глаголоподобность

  qokedy: 276 вхождений; line-final 3.6%
    голова «d»: fit-lift 2.38 (n=8), hold-lift 0.74
    голова «o»: fit-lift 0.90 (n=7), hold-lift 1.01
    голова «ch»: fit-lift 1.06 (n=6), hold-lift 0.66
    голова «y»: fit-lift 2.84 (n=5), hold-lift 0.18
    голова «q»: fit-lift 0.93 (n=5), hold-lift 2.28
**топ-голова выживает (hold-lift ≥1.5) ∧ final <30%: ОПРОВЕРГНУТ**

## Вердикт H18

П1 ✅ | П2 ❌ | П3 ✅ | П4 ✅ | П5 ✅ | П6 ❌
Выполнено 4/6

## Описательно: маркеры в двойнике (section_adapter, seed 101)

  -edy: 3.40% (fit-факт: 0.20%)
  chol/shol: 6.00%
  qo-: 8.28%
  qokedy: 0.64%
  daiin: 10.26%

## qokedy: частота и коллокаты по диалектам

A: qokedy 1/11619 = 0.01%
B: qokedy 275/24065 = 1.14%

B: топ-5 слов после qokedy: qokedy:16, qokeedy:15, chedy:11, shedy:9, otedy:7
B: топ-5 на позиции +2: qokedy:13, chedy:10, shedy:9, qokain:6, chdy:5
B: топ-5 слов перед qokedy: shedy:21, qokedy:16, chedy:14, qokeedy:12, qokeey:9

Примеры (B): cheos.ytedy.qokedy.ytedy.chekedy | pcho.qokedy.dar.sheo | saraiir.chekedy.qokedy.otedy.sar | y.etedy.qokedy.or.ai'he | yckheody.qokedy.deey.saldy | tshokeody.qokedy.qotedy.chepos
