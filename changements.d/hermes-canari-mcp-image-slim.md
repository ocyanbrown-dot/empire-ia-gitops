## 29/12 02:15Z : canari MCP Prometheus sur l'image node -slim (FOCUS point 3)

Le canari prometheus-mcp-canari retélécharge son image à presque chaque passage sur la tour : 1,8 Go pris puis rendus sur
le SSD. Variante -slim de la même version de Node : 83 Mo compressés au lieu de 447 (Docker Hub). npx y est présent.
Test : tests/test_canari_mcp_image_slim.py. Refs #826.
