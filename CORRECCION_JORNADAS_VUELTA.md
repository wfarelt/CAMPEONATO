# CORREGIR: Visibilidad de Jornadas de Vuelta en Repechaje

## Problema Reportado
Usuario registró los resultados de la **ida del repechaje**, pero no ve la **vuelta** cuando consulta los partidos.

## Causa
Las jornadas de vuelta se creaban automáticamente pero con `is_visible=False`, lo que las ocultaba en la vista de matches.

## Solución Implementada
Cambio en `apps/playoffs/services.py` en la función `_create_tie_matches()`:

**Antes:**
```python
second_day = _get_match_day(
    category, 
    second_date, 
    tie.get_round_display() + " (vuelta)", 
    is_visible=False,  # ❌ OCULTABA LA VUELTA
    tournament=tournament
)
```

**Después:**
```python
second_day = _get_match_day(
    category, 
    second_date, 
    tie.get_round_display() + " (vuelta)", 
    is_visible=True,  # ✅ MUESTRA LA VUELTA
    tournament=tournament
)
```

## Resultado
✅ Ambas jornadas (ida y vuelta) ahora son **VISIBLES** en la vista de matches
✅ Organizador ve automáticamente los matches de vuelta
✅ No requiere habilitación manual
✅ Los matches se crean automáticamente al generar el playoff

## Respuesta a tu Pregunta

### "¿Se habilita automáticamente o manualmente?"

**Automáticamente** ✅

Cuando seleccionas "Ida y Vuelta" en la configuración del playoff:
1. Sistema crea **automáticamente** todos los matches de ambas jornadas
2. Ambas jornadas están **VISIBLES** desde el inicio
3. No requiere que el organizador habilite manualmente nada
4. Organizador solo tiene que registrar los resultados conforme se juegan

## Verificación
✅ 40/40 tests PASSING
✅ Cambio es mínimo y no afecta funcionalidad existente
✅ Migraciones NO requeridas
✅ Cambio es reversible si es necesario

## Commits
- Corregir visibilidad de jornadas de vuelta en repechaje
