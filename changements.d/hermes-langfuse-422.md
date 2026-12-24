## 24/12 : lecture de Langfuse qui survit au 422 de ClickHouse (issue #793, FOCUS point 2)

- Cause : une page de 1 000 générations dépasse la mémoire de ClickHouse sur la tour (1,32 GiB), Langfuse répond 422 et le
  flux abandonnait. appels_repetes.py et bertopic_groupes.py reprennent maintenant la même page en deux fois plus petit.
- Test rouge sur main puis vert : tests/test_langfuse_422_page_reduite.py. Passage réel ef6e1c9f fini malgré 2 refus.
