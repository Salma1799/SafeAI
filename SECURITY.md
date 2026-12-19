# Sécurité

SafeAI tourne sur un PC du chantier, sans service cloud. Pour signaler une faille, ouvrez une issue privée (« Security advisory ») sur GitHub plutôt qu'une issue publique.

- Toute l'API demande une session (cookie HttpOnly, 12 h, enregistrée dans la base locale). Seuls la connexion, l'état du PC (`/api/health`) et la documentation sont publics.
- Le compte de démonstration (`demo@safeai.ma` / `safeai-2026`) est réservé aux démos : avant un pilote, changez-le avec `SAFEAI_EMAIL` et `SAFEAI_PASSWORD`.
- Les clés d'appareils sont affichées une seule fois à la création.
- Les images ne sont jamais enregistrées ; la base locale (`data/safeai.db`) ne contient que des décisions et des comptages.
- Le serveur doit rester sur le réseau local du chantier (pas d'exposition directe sur Internet).
