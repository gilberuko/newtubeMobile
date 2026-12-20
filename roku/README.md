# OTTMTY-TUBE para Roku

Cliente de YouTube para Roku, basado en [Playlet](https://github.com/iBicha/playlet) de Brahim Hadriche (iBicha),
bajo licencia **AGPL-3.0** (ver `LICENSE`). Al distribuir la app hay que dejar disponible este código fuente.

## Qué cambia respecto a Playlet

- Inicio de sesión con usuario y contraseña ligado al panel OTTMTY (mismo flujo que las apps Tube de Android).
  El login se pide antes de cargar la app: `playlet-app/src/components/LoginScreen` y `PanelLoginTask`.
- Sesión guardada en el registro de la Roku (sección `OTTMTY`); si no hay internet al abrir, se conserva.
- Menú sin "Información" ni "Control remoto"; en su lugar está **Cuenta** (usuario, vencimiento y cerrar sesión).
- Todo el texto visible dice OTTMTY-TUBE y el logo es el de las apps Tube.
- Solo usa la librería que viene dentro de la app (no descarga otra de internet) y los diagnósticos vienen apagados.
- El panel reconoce este equipo con la clave `tuberoku` (ver `playlet-app/src/source/PanelConfig.bs`).

## Compilar

GitHub Actions (`.github/workflows/roku.yml`) genera `OTTMTY-TUBE-Roku.zip`. Se instala en la Roku desde el
modo desarrollador (página de la IP de la Roku > Upload).
