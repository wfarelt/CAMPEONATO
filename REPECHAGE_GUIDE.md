# Guía: Sistema de Playoffs con Repechaje

## 📋 Descripción General

Este documento describe cómo usar el nuevo sistema de playoffs con repechaje implementado en CAMPEONATO. Este formato es ideal para campeonatos con 15 o más equipos donde:

- **Los primeros N equipos clasifican directamente** a la fase final
- **Los siguientes M equipos juegan un repechaje** (ida y vuelta o partido único) para determinar quién más clasifica
- **Ambas fases se juegan secuencialmente** (primero repechaje, luego final)

### Ejemplo Práctico: 15 Equipos

```
15 Equipos Totales
├── 4 Equipos: Clasifican Directo (Descansan en Repechaje)
├── 8 Equipos: Juegan Repechaje
│   ├── Llave 1: Equipo #5 vs Equipo #12
│   ├── Llave 2: Equipo #6 vs Equipo #11
│   ├── Llave 3: Equipo #7 vs Equipo #10
│   └── Llave 4: Equipo #8 vs Equipo #9
│       └── 4 Ganadores
└── Fase Final: 8 Equipos (4 Directos + 4 Ganadores Repechaje)
    ├── Cuartos de Final
    ├── Semifinales
    ├── Tercer Puesto (Opcional)
    └── Final
```

---

## 🔧 Configuración

### 1. Configurar League Settings

Acceder a **Admin > Configuración de Liga** (League Settings)

#### Campos Importantes:

| Campo | Valor Ejemplo | Descripción |
|-------|---------------|-------------|
| **Formato de Playoff** | "Con Repechaje" | Seleccionar el tipo de playoff |
| **Equipos Clasificados Directamente** | 4 | Cuántos equipos no juegan repechaje |
| **Equipos en Repechaje** | 8 | Cuántos equipos juegan la fase de repechaje |
| **Total de Equipos en Playoff Final** | 8 | Resultado final: directos + ganadores repechaje |
| **Habilitar Playoffs** | ✓ | Marcar para activar |
| **Rondas a Ida y Vuelta** | ✓/✗ | Aplica a repechaje y playoff final |
| **Final a Ida y Vuelta** | ✓/✗ | Solo para la final (opcional diferente) |

#### Validaciones Automáticas:

- `Total Equipos >= Directos + Repechaje`
- `Total en Final = Directos + (Repechaje / 2)`
- Repechaje debe ser número par (8, 10, 12, etc.)

---

## 🎯 Generar Playoffs con Repechaje

### Desde la Interfaz de Administración

1. Ir a **Playoffs** (en el navegador principal)
2. Hacer clic en **"Generar Cuadro"**
3. Completar el formulario:
   - **Fecha del Repechaje** (Ida)
   - **Hora del Repechaje**
   - **Cancha**
   - **Formato**: Partido Único o Ida y Vuelta
   - Si es Ida/Vuelta: Fecha y Hora de Vuelta
4. Hacer clic en **"Generar"**

### Resultado:

El sistema crea automáticamente:

1. **Playoff de Repechaje** (Fase 1)
   - 4 llaves (para 8 equipos)
   - Partidos programados según formato seleccionado

2. **Playoff Final** (Fase 2)
   - 4 llaves vacías para cuartos de final
   - Se completan automáticamente cuando repechaje termina

---

## 📊 Estructura de Llaves

### Repechaje - Emparejamientos

Los equipos se emparejan así (de mayor a menor ranking):

```
Posición 1 (Mayor):  Equipo #5 vs Equipo #12
Posición 2:          Equipo #6 vs Equipo #11
Posición 3:          Equipo #7 vs Equipo #10
Posición 4:          Equipo #8 vs Equipo #9
```

**Lógica:** `HOME = Puesto (5,6,7,8) | AWAY = Puesto (12,11,10,9)`

Después del repechaje, los 4 ganadores se emparejan así en la **Fase Final**:

```
Cuartos - Posición 1:  Equipo #1 (home) vs Ganador Llave 1 Repechaje (away)
Cuartos - Posición 2:  Equipo #2 (home) vs Ganador Llave 2 Repechaje (away)
Cuartos - Posición 3:  Equipo #3 (home) vs Ganador Llave 3 Repechaje (away)
Cuartos - Posición 4:  Equipo #4 (home) vs Ganador Llave 4 Repechaje (away)
```

---

## ⚙️ Flujo de Juego

### Fase 1: Repechaje

```mermaid
Repechaje Programado
        ↓
  [4 Llaves Activas]
  5-12, 6-11, 7-10, 8-9
        ↓
  Jugar Partidos
  (Ida y Vuelta o Único)
        ↓
  [4 Llaves Resueltas]
  Ganador 1, 2, 3, 4
        ↓
  → Avanzar a Fase Final
```

### Fase 2: Playoff Final

```mermaid
Repechaje Finalizado
        ↓
  [Auto-Completar Cuartos]
  1 vs G1, 2 vs G2, 3 vs G3, 4 vs G4
        ↓
  Programar Cuartos (Fecha/Hora/Cancha)
        ↓
  Jugar Cuartos
        ↓
  [2 Semifinales Auto-Generadas]
        ↓
  Jugar Semifinales
        ↓
  [Final Auto-Generada]
  Jugar Final
        ↓
  ✅ Campeón
```

---

## 🔄 Auto-Completar Cuartos de Final

**El sistema automáticamente completa los emparejamientos de cuartos cuando:**

1. ✓ Se resuelve la última llave del repechaje
2. ✓ El sistema detecta que todas las llaves están completas
3. ✓ Automáticamente llama a `finalize_repechage_and_start_final()`

**Acciones Automáticas:**

- Detecta automáticamente cuando todas las llaves del repechaje están resueltas
- Obtiene los 4 ganadores del repechaje ordenados por posición
- Obtiene los 4 equipos directos del ranking de standings
- Llena los 4 slots de cuartos con los emparejamientos correctos:
  - **QF Posición 1:** Equipo #1 (home) vs Ganador Repechaje Posición 1 (away)
  - **QF Posición 2:** Equipo #2 (home) vs Ganador Repechaje Posición 2 (away)
  - **QF Posición 3:** Equipo #3 (home) vs Ganador Repechaje Posición 3 (away)
  - **QF Posición 4:** Equipo #4 (home) vs Ganador Repechaje Posición 4 (away)
- Mantiene el estado `is_active = True` en ambas fases

**Ejemplo de Flujo:**

```
Usuario registra resultado partido #4 de repechaje
              ↓
Sistema ejecuta resolve_tie()
              ↓
Sistema ejecuta _advance_tie()
              ↓
Sistema detecta: "Es repechaje y NO hay llaves sin resolver"
              ↓
Sistema verifica: "Cuartos de final NO están poblados"
              ↓
Sistema ejecuta automáticamente: finalize_repechage_and_start_final()
              ↓
✅ Cuartos de final se pueblan automáticamente
              ↓
Usuario ve cuartos listos para programar
```

---

## 🛠️ Mantenimiento y Cambios

### Ver Estado del Repechaje

**Admin > Playoffs** → Filtrar por "Repechaje"

- Ver todas las llaves
- Verificar resultados de partidos
- Registrar penales si es necesario
- Cambiar resultados si hay error administrativo

### Ver Estado del Playoff Final

**Admin > Playoffs** → Filtrar por "Final"

- Ver cuartos, semifinales, final
- Verificar que se auto-completaron correctamente
- Programar cuartos una vez que repechaje termina

### Desactivar/Reactivar

Si hay error:

```python
# En Django Shell o Admin
from apps.playoffs.models import Playoff

repechage = Playoff.objects.get(phase='repechage', tournament_id=1)
repechage.is_active = False
repechage.save()

final = Playoff.objects.get(phase='final', tournament_id=1)
final.is_active = False
final.save()
```

---

## 📝 Modelos de Base de Datos

### LeagueSettings (Nuevo en v2)

```python
playoff_format = "with_repechage"  # o "standard"
direct_qualified = 4               # Equipos que descansan en repechaje
repechage_teams = 8                # Equipos que juegan repechaje
teams_classified = 8               # Total en playoff final
```

### Playoff (Extendido en v2)

```python
phase = "repechage"  # o "final"
parent_playoff = None  # Referencia a fase anterior (repechaje → final)
```

### PlayoffTie (Extendido en v2)

```python
round = "repechage"  # Nueva ronda para fase 1
# Otras rondas: round_of_64, round_of_32, quarterfinal, semifinal, final, etc.
```

---

## 🔗 Funciones de Servicio

### Generar Playoff con Repechaje

```python
from apps.playoffs.services import generate_playoff_with_repechage

repechage, final = generate_playoff_with_repechage(
    category="seniors",
    match_date=date(2026, 6, 1),
    match_time=time(10, 0),
    tournament=tournament_obj,
    repechage_home_and_away=True,  # Ida y vuelta
    final_home_and_away=True,      # Ida y vuelta
)
```

### Finalizar Repechaje y Completar Final

```python
from apps.playoffs.services import finalize_repechage_and_start_final

try:
    finalize_repechage_and_start_final(repechage_playoff)
except ValidationError as e:
    print(f"Error: {e.messages}")
```

---

## ✅ Validaciones Implementadas

| Validación | Error | Solución |
|-----------|-------|----------|
| Pocos equipos | "Se necesitan al menos X equipos" | Inscribir más equipos |
| Formato no es repechaje | "Esta configuración no está establecida para usar repechaje" | Cambiar `playoff_format` en settings |
| Ya hay playoff activo | "Ya existe un cuadro activo" | Desactivar playoff anterior |
| Hay partidos pendientes | "Aún hay partidos de la fase regular pendientes" | Finalizar liga primero |
| Repechaje no termina | "Aún hay X llaves sin resolver" | Jugar/Resolver partidos faltantes |

---

## 🧪 Testing

Ejecutar tests del repechaje:

```bash
python manage.py test apps.playoffs.tests.PlayoffWithRepechageTests -v 2
```

Tests Incluidos:

- ✓ Crear 2 fases (repechaje + final)
- ✓ Verificar 4 llaves en repechaje
- ✓ Validar emparejamientos correctos
- ✓ Verificar cuartos vacíos inicialmente
- ✓ Validar necesidad de equipos suficientes
- ✓ Validar formato debe ser "con_repechaje"

---

## 📚 Ejemplos de Uso

### Caso 1: 15 Equipos, 4 Directos + Repechaje

```
Configuración:
- playoff_format = "with_repechage"
- direct_qualified = 4
- repechage_teams = 8
- teams_classified = 8

Resultado:
- Repechaje: 8 equipos (5-12) → 4 ganadores
- Final: 8 equipos (1-4 + ganadores)
```

### Caso 2: 12 Equipos, 4 Directos + Repechaje

```
Configuración:
- direct_qualified = 4
- repechage_teams = 8
- teams_classified = 8

Resultado:
- Standings: 1,2,3,4 directos | 5,6,7,8,9,10,11,12 repechaje
- Repechaje: 5v12, 6v11, 7v10, 8v9
- Final: 1-4 vs Ganadores
```

### Caso 3: 20 Equipos, 6 Directos + Repechaje

```
Configuración:
- direct_qualified = 6
- repechage_teams = 8
- teams_classified = 10

Resultado:
- Repechaje: 8 equipos (7-14) → 4 ganadores
- Final: 10 equipos (1-6 + 4 ganadores)
```

---

## 🚀 Próximos Pasos

### Funciones Futuras (Si se requieren)

- [ ] Auto-detectar cambios en standings y recalcular repechaje
- [ ] Permitir 3+ fases (Repechaje → Pre-Final → Final)
- [ ] Cambiar equipos directo/repechaje tras partido pendiente
- [ ] Reporte de "Simulación de Repechaje" antes de generar
- [ ] API REST para consultar fase actual
- [ ] Notificaciones cuando repechaje termina

---

## 📞 Soporte

Para problemas o preguntas:

1. Revisar esta guía
2. Consultar tests en `apps/playoffs/tests.py`
3. Ver modelos en `apps/playoffs/models.py`
4. Ver servicios en `apps/playoffs/services.py`

---

**Versión:** 2.0  
**Fecha:** Diciembre 2026  
**Autor:** Sistema CAMPEONATO
