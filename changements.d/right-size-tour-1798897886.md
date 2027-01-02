## Focus point 6

Right-size tour : réservations mémoire alignées au pic RSS 2j, memory_max en filet
(oversubscription=true). openbao 256->64 (+memory_max 256), changedetection 256->160,
graphiti-mcp 345->256. Libère ~377 Mo -> débloque le placement de shopify-mcp (memory exhausted).
Réversible, réservation != limite, aucune donnée touchée.

Refs #1147
