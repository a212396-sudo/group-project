## people
rows=615, columns=8
duplicate rows=0

column | missing | distinct
---|---|---
person_id | 0 | 615
full_name | 0 | 185
email | 0 | 600
phone | 0 | 600
mykad | 0 | 600
state | 0 | 13
district | 0 | 40
signup_date | 0 | 436

## interactions
rows=4000, columns=9
duplicate rows=0

column | missing | distinct
---|---|---
interaction_id | 0 | 4000
person_id | 0 | 598
date | 0 | 636
state | 0 | 13
district | 0 | 40
interaction_type | 0 | 5
channel | 0 | 4
amount_myr | 1976 | 1900
notes | 0 | 92

## CBC_L
rows=8727, columns=23
duplicate rows=0

column | missing | distinct
---|---|---
SEQN | 0 | 8727
WTPH2YR | 0 | 7425
LBXWBCSI | 1134 | 146
LBXLYPCT | 1145 | 558
LBXMOPCT | 1145 | 161
LBXNEPCT | 1145 | 598
LBXEOPCT | 1145 | 159
LBXBAPCT | 1145 | 36
LBDLYMNO | 1145 | 76
LBDMONO | 1145 | 19
LBDNENO | 1145 | 125
LBDEONO | 1145 | 26
LBDBANO | 1145 | 5
LBXRBCSI | 1134 | 319
LBXHGB | 1134 | 111
LBXHCT | 1134 | 266
LBXMCVSI | 1134 | 413
LBXMC | 1134 | 82
LBXMCHSI | 1134 | 194
LBXRDW | 1134 | 115
LBXPLTSI | 1134 | 441
LBXMPSI | 1134 | 68
LBXNRBC | 1145 | 14

## DEMO_L
rows=11933, columns=27
duplicate rows=0

column | missing | distinct
---|---|---
SEQN | 0 | 11933
SDDSRVYR | 0 | 1
RIDSTATR | 0 | 2
RIAGENDR | 0 | 2
RIDAGEYR | 0 | 81
RIDAGEMN | 11556 | 26
RIDRETH1 | 0 | 5
RIDRETH3 | 0 | 6
RIDEXMON | 3073 | 3
RIDEXAGM | 9146 | 241
DMQMILIZ | 3632 | 4
DMDBORN4 | 19 | 3
DMDYRUSR | 10058 | 9
DMDEDUC2 | 4139 | 7
DMDMARTZ | 4141 | 6
RIDEXPRG | 10430 | 4
DMDHHSIZ | 0 | 7
DMDHRGND | 7818 | 3
DMDHRAGZ | 7809 | 5
DMDHREDZ | 8187 | 4
DMDHRMAZ | 7913 | 4
DMDHSEDZ | 9806 | 4
WTINT2YR | 0 | 9821
WTMEC2YR | 0 | 8138
SDMVSTRA | 0 | 15
SDMVPSU | 0 | 2
INDFMPIR | 2041 | 472

## openfda
rows=1000, repeated report ids=500

## duplicate checks (people)
- person_id: 0 repeats
- full_name: 430 repeats
- mykad: 15 repeats
- email: 15 repeats
- phone: 15 repeats

sample dates: ['2026-04-29', '2025-06-27', '2026-08-18', '2025-03-09', '2025-07-29', '2025-09-27', '2025-07-26', '2026-09-21', '2025-02-16', '2025-07-11']