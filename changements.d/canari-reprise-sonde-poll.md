# Canari reprise Prefect (module 271) : la preuve ne ment plus

## Une seule réalité — FOCUS point 3

La sonde `canari-reprise-prefect` (preuve de la reprise zéro-perte, module 271) lisait les états des
task runs **une seule fois**, juste après que le flux ait atteint `Completed`. Or l'état terminal du
flux devance, dans l'API Prefect, la propagation de l'état de sa **dernière** tâche (`etape-finale`) :
la sonde la voyait encore non-`Completed` et poussait un faux rouge `cached=True finale=False flux=True`
— un `page` à 23:47 UTC le 31/12 alors que la reprise avait bel et bien eu lieu (run forcé à 03:46 UTC
reverdi du premier coup).

Correctif : après `Completed` du flux, on **relit** les task runs jusqu'à voir `etape-persistee`
« Cached » **ET** `etape-finale` « Completed » (borné à ~60 s), au lieu d'un unique échantillon. Les
trois preuves restent exigées à l'identique — on ne retire que le décalage de lecture qui faisait
mentir la sonde. Une preuve fiable = une seule réalité, pas un rouge qui clignote.

Refs : #414
