## 28/12 17:40Z : audit-doctrine, une mesure absente n'est plus une divergence (FOCUS point 4)

SloBudgetAuditDoctrineTravail en feu sans aucune sonde rouge sur 12 h : 158 relevés absents sur 2 880 en 24 h (Gatus
relancé ou rechargé) comptaient comme erreurs. L'objectif ne compte plus que les relevés présents, comme
slo/soul-regles.yaml sur les deux mêmes sondes. Test : outils/tests_prometheus/sloth_audit_doctrine.yml. Refs #835.
