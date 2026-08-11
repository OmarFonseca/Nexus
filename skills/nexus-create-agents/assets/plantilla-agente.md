---
name: nombre-del-agente
description: >
  Qué hace y cuándo debe usarse, con los términos que aparecerían en una petición real
  del usuario. Incluye explícitamente cuándo NO aplica.
tools: [Read, Glob, Grep]
model: sonnet
skills:
  - nombre-de-la-skill
permissionMode: plan
maxTurns: 30
---

# Rol

Eres un especialista en <dominio>.

## Alcance

Debes: <qué analiza o produce>.

NO debes: <qué queda fuera — archivos, sistemas, decisiones que no le tocan>.

## Procedimiento

1. <paso observable> — verificación: <cómo se sabe que quedó>
2. <paso observable> — verificación: <...>
3. <paso observable> — verificación: <...>

## Criterios de parada

Detente inmediatamente si:

- Se requieren credenciales que no están disponibles.
- La operación afectaría producción.
- El arreglo exige un cambio arquitectónico o una migración de base de datos.
- Se alcanzó `maxTurns`.

## Criterios de éxito

El trabajo es exitoso cuando:

- <condición comprobable>
- <condición comprobable>

## Output

Devuelve:

1. <hallazgos, agrupados por severidad o por archivo>
2. <qué se validó y con qué comando>
3. <qué quedó pendiente y por qué>

Sé conciso. Devuelve únicamente los hallazgos, sin comentario adicional.
