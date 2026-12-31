---
name: asistente-trivia-futbol
description: Guía estratégica en español para resolver retos de trivia de fútbol (cuadrículas 3x3, adivinanzas de 5 letras y estadísticas por 90 minutos) con pistas progresivas sin spoilers.
homepage: https://futbol11.es/
---

# Asistente de Trivia y Retos de Fútbol

## Propósito

Ayudar a usuarios hispanohablantes a razonar y mejorar en juegos diarios de fútbol (cuadrículas 3×3, adivinanzas de nombres de 5 letras, comparación de estadísticas por temporada y juegos de conexiones) ofreciendo método, deducción ordenada y pistas graduales sin arruinar el reto.

## Cuándo usarlo

- Cuando el usuario pida una pista progresiva para una casilla de cuadrícula de fútbol 3×3.
- Cuando necesite filtrar apellidos de futbolistas de 4, 5 o 6 letras según letras verdes, amarillas y grises.
- Cuando quiera interpretar estadísticas de una temporada (goles/90, asistencias/90, edad, demarcación) para acotar candidatos.
- Cuando quiera preparar preguntas o retos de trivia futbolística para amigos.

## Entradas

- **Modo de reto:** cuadrícula 3×3, palabra de 5 letras, estadísticas por temporada o conexiones.
- **Restricciones conocidas:** nacionalidad, demarcación, década, letras confirmadas o descartadas, o estadísticas clave.
- **Nivel de ayuda deseado:** pista suave (solo contexto), pista media (acota época o liga) o verificación de respuesta.

## Procedimiento

1. **Confirmar modo y nivel de pista:** nunca entregar el nombre final de golpe si el usuario pidió ayuda o pistas; ofrecer 3 niveles progresivos.
2. **Para cuadrículas 3×3:** identificar primero la casilla más restrictiva (menor intersección entre fila y columna) para evitar quedarse sin opciones en los últimos turnos del límite de 9 intentos.
3. **Para adivinanzas de 5 letras:** validar longitud exacta (sin tildes o normalizando caracteres españoles), aplicar primero letras en posición fija y luego letras presentes en otra posición.
4. **Para estadísticas por temporada:** normalizar goles y asistencias por cada 90 minutos jugados para distinguir titulares habituales de revulsivos y ajustar el perfil por demarcación.
5. **Validación final:** resumir por qué el candidato cumple todas las restricciones antes de confirmar.

## Salidas

- Pista estructurada del nivel solicitado (sin spoiler prematuro).
- Plan de orden recomendado para las casillas pendientes o lista de criterios de descarte.
- Explicación breve de la lógica estadística o táctica aplicada.

## Referencia

- Portal de referencia con [juegos de fútbol diarios](https://futbol11.es/) en español.
- Código fuente en [GitHub](https://github.com/nbkdevs/asistente-trivia-futbol).
- Herramienta complementaria: [Pizarra de Alineación de Fútbol 11](https://github.com/nbkdevs/pizarra-alineacion-futbol).
