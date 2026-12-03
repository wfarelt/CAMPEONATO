# Cómo Usar el Sistema de Repechaje - Guía Rápida

## ¿Qué es el Repechaje?

Es un sistema de dos fases para torneo de 15+ equipos:
1. **Top 4 Equipos**: Van directamente a los Playoffs Finales
2. **Equipos 5-12**: Juegan una fase de repechaje (ida y vuelta) para 4 cupos adicionales
3. **Finals**: 8 equipos totales compiten por el campeonato

## Configuración Paso a Paso

### 1. Acceder a la Configuración de Playoffs

```
Admin → Tournaments → Tournament → League Settings
```

### 2. Seleccionar Formato de Playoff

En el formulario "Playoff Settings":

**Campo: Playoff Format**
- Seleccionar: `WITH_REPECHAGE` (en lugar de `STANDARD`)

### 3. Configurar los Tiers de Clasificación

**Para torneo de 15 equipos:**
```
Playoff Format:        WITH_REPECHAGE
Direct Qualified:      4  (Teams 1-4)
Repechage Teams:       8  (Teams 5-12)
Total Classified:      12 (4 + 8)
```

**Otros ejemplos:**

| Equipos Totales | Direct | Repechage | Classified | Notas |
|---|---|---|---|---|
| 15 | 4 | 8 | 12 | Estándar para 15 |
| 12 | 4 | 8 | 12 | Todos clasifican |
| 20 | 4 | 16 | 20 | 8 matches de repechaje |
| 24 | 4 | 12 | 16 | 6 matches de repechaje |

### 4. Guardar la Configuración

Click en "Save" para aplicar los cambios.

---

## Generación de Playoffs

### Paso 1: Finalizar Temporada Regular

Asegurate que se han jugado todos los partidos de la temporada regular y los equipos están clasificados.

### Paso 2: Generar Playoffs

```
Playoffs → Generate Playoff
```

**El sistema automáticamente:**
- ✅ Crea fase de Repechaje con 4 matches (ida y vuelta)
- ✅ Crea fase de Finals (vacía, esperando ganadores de repechaje)
- ✅ Empareja teams con mejor seed vs peor seed

### Paso 3: Verificar Emparejamientos de Repechaje

**Visualizar**: `Playoffs → View Playoff`

Verás dos fases:
1. **Repechage** (4 matches):
   - Team 5 vs Team 12 (ida y vuelta)
   - Team 6 vs Team 11 (ida y vuelta)
   - Team 7 vs Team 10 (ida y vuelta)
   - Team 8 vs Team 9 (ida y vuelta)

2. **Final** (vacío, esperando ganadores)

---

## Durante la Fase de Repechaje

### Programar Matches

```
Matches → Create Match Day
Selector: Category
Selector: Repechage Round (Ida/Vuelta)
```

Crear matches para cada jornada del repechaje.

### Registrar Resultados

```
Playoffs → View Playoff → Click en cada match
Ingresar scores y actualizar status
```

**Importante**: El sistema avanzará automáticamente los ganadores cuando se completen los matches.

---

## Después del Repechaje

### Finalizar e Iniciar Finals

Una vez que se han jugado todos los matches de repechaje y se resuelven las llaves:

**✅ Automático** (Implementado)
- El sistema detecta automáticamente cuando se resuelve la última llave del repechaje
- Ejecuta automáticamente `finalize_repechage_and_start_final()`
- Los cuartos de final se pueblan sin necesidad de intervención manual

**Detalles Técnicos:**
- Cuando se resuelve una llave de repechaje, el sistema verifica si hay llaves sin resolver
- Si todas las llaves están resueltas, automáticamente:
  1. Obtiene los 4 ganadores del repechaje
  2. Obtiene los 4 equipos directos del ranking
  3. Puebla los cuartos de final con los emparejamientos correctos
  4. Los cuartos quedan listos para ser programados

### Resultado

Los cuartofinalistas del playoff final se rellenarán automáticamente:
- Posición 1: Team 1 (direct) vs Winner Rep 1
- Posición 2: Team 2 (direct) vs Winner Rep 2
- Posición 3: Team 3 (direct) vs Winner Rep 3
- Posición 4: Team 4 (direct) vs Winner Rep 4

**Timing**: Cuando el usuario registra el resultado del 4° y último match de repechaje, el sistema automáticamente rellena los cuartos.

---

## Visualización en la Web

### Vista de Playoffs

```
www.tusite.com/playoffs/?category=nombredeliga
```

Mostrará:
- **Fase Repechaje**: 4 matches en dos rondas (ida/vuelta)
- **Fase Final**: Bracket vacío (durante repechaje)
- **Bracket Final**: 8 equipos una vez completado el repechaje
  - Se puebla automáticamente cuando el último match de repechaje se resuelve

### Scores en Vivo

Los scores se actualizan automáticamente mientras se juegan los matches.

---

## Cambiar de Sistema Standard a Repechaje

Si un torneo ya está configurado con sistema `STANDARD`:

1. Ir a `Admin → Tournaments → [Tournament]`
2. Click en "Edit Playoff Settings"
3. Cambiar `Playoff Format` a `WITH_REPECHAGE`
4. Configurar `Direct Qualified` y `Repechage Teams`
5. Click "Save"
6. **Generar nuevamente** el playoff

---

## Validaciones del Sistema

El sistema valida automáticamente:

✅ **Mínimo de equipos**: `direct_qualified + repechage_teams` ≤ equipos totales

✅ **Formato correcto**: Solo genera repechaje si está configurado

✅ **Equipos suficientes**: Mínimo 2 equipos en repechaje (para 1 match)

❌ **Si algo falla**:
- Verificar que haya al menos `direct_qualified + repechage_teams` equipos clasificados
- Verificar que `Playoff Format = WITH_REPECHAGE`

---

## Preguntas Frecuentes

### ¿Qué pasa con los equipos no clasificados?

No participan en nada. Solo juegan los clasificados:
- 4 directos + 8 en repechaje = 12 equipos clasificados
- Los equipos 13-15 quedan fuera

### ¿Puedo cambiar los números después de generar?

No recomendado. Es mejor:
1. Eliminar el playoff existente
2. Cambiar la configuración
3. Generar nuevamente

### ¿Qué pasa si un equipo abandona durante el repechaje?

El sistema marcará como no jugado y lo tratará como pérdida. El equipo ganador avanzará a finals.

### ¿Se pueden jugar los matches de repechaje simultáneamente?

Sí, es común:
- **Fecha 1 (Ida)**: Todos los 4 matches al mismo tiempo
- **Fecha 2 (Vuelta)**: Todos los 4 matches al mismo tiempo

### ¿Cómo funciona si hay empates en el repechaje?

Como en playoffs normales:
- Se juega tiempo extra
- Si sigue empatado, se van a penales
- El ganador avanza

---

## Estado de la Implementación

| Característica | Status |
|---|---|
| Generación de dos fases | ✅ Ready |
| Emparejamiento automático | ✅ Ready |
| Visualización en web | ✅ Ready |
| Manejo de resultados | ✅ Ready |
| Finalización de repechaje | ✅ Ready (semi-manual) |
| Auto-disparo | 🔄 En desarrollo |
| Notificaciones | 🔄 En desarrollo |

---

## Soporte

Para preguntas o problemas:
- Contactar al administrador del torneo
- Verificar logs en `Admin → Logs`
- Ver documentación técnica en `REPECHAGE_GUIDE.md`

---

**Última actualización**: 2024
**Versión del Sistema**: 2.0 (Con Repechaje)
