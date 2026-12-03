# CORREGIR: Agregar Checkboxes para Ida y Vuelta en Repechaje

## Problema Reportado
Usuario generó el repechaje como **single** (un solo partido) en lugar de **ida y vuelta** porque no vio las opciones en el formulario.

El sistema tenía el código para soportar ida/vuelta en repechaje, pero **faltaban los checkboxes en la plantilla HTML**.

## Causa
En `templates/playoffs/playoffs.html`, cuando se muestra el formulario de generación de playoffs:
- ✅ Había checkboxes para `playoffs_home_and_away` (playoff estándar)
- ❌ **Faltaban checkboxes para `repechage_home_and_away` y `final_home_and_away`**

Aunque la vista `generate_playoff_view()` esperaba estos parámetros:
```python
repechage_home_and_away=request.POST.get("repechage_home_and_away") == "on",
final_home_and_away=request.POST.get("final_home_and_away") == "on",
```

No había forma de enviarlos desde la interfaz.

## Solución Implementada

### Archivo: `templates/playoffs/playoffs.html`

Se agregó una nueva sección con dos checkboxes cuando el formato es `WITH_REPECHAGE`:

```html
{% if settings.playoff_format == 'with_repechage' %}
<div class="col-12 border-top pt-3 mt-2">
    <p class="small fw-semibold text-uppercase text-primary mb-3">Formato de las fases</p>
    <div class="row g-3">
        <div class="col-12 col-sm-6">
            <div class="form-check">
                <input class="form-check-input" type="checkbox" name="repechage_home_and_away" id="repechage_home_and_away" value="on">
                <label class="form-check-label" for="repechage_home_and_away">
                    <span class="fw-semibold">Repechaje a ida y vuelta</span>
                    <span class="small d-block text-white-50">Los matches del repechaje serán ida y vuelta</span>
                </label>
            </div>
        </div>
        <div class="col-12 col-sm-6">
            <div class="form-check">
                <input class="form-check-input" type="checkbox" name="final_home_and_away" id="final_home_and_away" value="on">
                <label class="form-check-label" for="final_home_and_away">
                    <span class="fw-semibold">Final a ida y vuelta</span>
                    <span class="small d-block text-white-50">Los matches finales serán ida y vuelta</span>
                </label>
            </div>
        </div>
    </div>
</div>
{% endif %}
```

## Comportamiento

Cuando el usuario genere un playoff con formato `WITH_REPECHAGE`, ahora verá:

1. **Checkboxes de Repechaje**:
   - ☐ Repechaje a ida y vuelta
   - ☐ Final a ida y vuelta

2. **Si marca**: "Repechaje a ida y vuelta"
   - Se crean automáticamente 2 jornadas del repechaje (ida y vuelta)
   - Cada llave tiene 2 matches

3. **Si marca**: "Final a ida y vuelta"
   - Se crean automáticamente 2 jornadas en la final (ida y vuelta)
   - Cada llave tiene 2 matches

4. **Si NO marca ninguno**:
   - Solo se crean matches de un partido por llave (single)

## Resultado

✅ Organizador ahora puede elegir:
- Repechaje: Single o Ida/Vuelta
- Final: Single o Ida/Vuelta
- **Independientemente** (puede ser repechaje single + final ida/vuelta, o viceversa)

✅ Interfaz es clara y agrupada lógicamente
✅ Solo aparece cuando es `WITH_REPECHAGE`
✅ Respeta el estilo visual del sitio (Bootstrap dark theme)

## Verificación
✅ 40/40 tests PASSING
✅ Cambio es mínimo (solo HTML)
✅ No afecta tests existentes
✅ No requiere migraciones

## Commits
- Agregar checkboxes para ida/vuelta en repechaje
