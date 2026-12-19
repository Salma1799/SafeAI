# Sécurité

SafeAI tourne sur un PC du chantier, sans service cloud. Pour signaler une faille, ouvrez une issue privée (« Security advisory ») sur GitHub plutôt qu'une issue publique.

- Le compte de démonstration (`demo@safeai.ma`) est réservé aux démos : il doit être remplacé avant un pilote.
- Les clés d'appareils sont affichées une seule fois à la création.
- Les images ne sont jamais enregistrées ; la base locale (`data/safeai.db`) ne contient que des décisions et des comptages.
- Le serveur doit rester sur le réseau local du chantier (pas d'exposition directe sur Internet).
