# cosas que faltan
# adaptarlo al codigo que tenemos en flask, la logica se encuentra bien, los inputs hay que cambiarlos
# la fecha de hoy dentro del codigo hay que cambiarla por la fecha en la cual se genera el dialogo de inasistencia
# cada mensaje ademas tiene que estar asociado a un trabajador dentro de la base de datos y ser mostrada en la app del empleador


from gpt4all import GPT4All
from datetime import date, timedelta, datetime
import re

model = GPT4All("mistral-7b-instruct-v0.1.Q4_0.gguf", device="cpu" ) # modelo usado

NUMEROS_PALABRA = { # diccionario de palabras, esto sirve cuando se dan los numeros de ausencia en palabras
    "un": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10
}

def resumir_mensaje(mensaje): # prompt usado para la ia
    """Usa GPT4All para generar un resumen conciso del mensaje siempre en español"""
    prompt = f"""
    Resume de forma breve y clara este mensaje en ESPAÑOL para usarlo como motivo en una tabla de inasistencias,
    corrigiendo errores ortográficos y manteniendo el contexto: "{mensaje}".
    Solo responde con el texto resumido en español, sin explicaciones, en caso de improperios o groserias de todo tipo esa parte del mensaje resumido.
    """
    with model.chat_session():
        resumen = model.generate(prompt, max_tokens=35, temp=0.0) # parametros ia, mas tokens, respuesta mas larga, mayor temp respuestas mas creativas
    return resumen.strip().replace("'", "''")  


def detectar_categoria(mensaje_resumido): #deteccion de categorias a partir del mensaje de la ia
    #Detecta categoría basado en el mensaje resumido corregido
    mensaje_lower = mensaje_resumido.lower()
    if any(x in mensaje_lower for x in ['accidente', 'choque', 'lesión']):
        return 'accidente'
    elif any(x in mensaje_lower for x in ['personal', 'asunto personal']):
        return 'asunto personal'
    elif any(x in mensaje_lower for x in ['médico', 'hospital', 'doctor', 'licencia']):
        return 'medico'
    elif any(x in mensaje_lower for x in ['familiar', 'familia', 'compromiso familiar']):
        return 'asunto familiar'
    else:
        return 'otros' # si no entra en estas categorias, pasará a otros

def extraer_fechas(mensaje):
    # Buscar fechas en formato dd/mm o dd/mm/yyyy
    fechas = re.findall(r'(\d{1,2}/\d{1,2}(?:/\d{2,4})?)', mensaje)
    fechas_convertidas = []
    for f in fechas:
        try:
            if len(f.split('/')) == 2:  # si no tiene año, agregar año actual
                f += f"/{date.today().year}"
            fechas_convertidas.append(datetime.strptime(f, "%d/%m/%Y").date()) # devuelve con el formato datetime.time
        except:
            continue
    return fechas_convertidas

def extraer_dias(mensaje):
    # detectamos números en dígitos
    match = re.search(r'(\d+)\s*d[ií]as?', mensaje.lower())
    if match:
        return int(match.group(1))
    # Si no hay dígitos, buscamos números escritos en palabras
    for palabra, valor in NUMEROS_PALABRA.items():
        if re.search(rf'{palabra}\s*d[ií]as?', mensaje.lower()):
            return valor
    return None # si no encuentra, devuelve none

# Función principal 
def generar_insert_postgres(mensaje):
    motivo = resumir_mensaje(mensaje)           # mensaje resumido y corregido
    categoria = detectar_categoria(motivo)      # Categoria basada en el resumen
    hoy = date.today() # toma la fecha de hoy

    fechas = extraer_fechas(mensaje)
    dias = extraer_dias(mensaje)

    # Inicializar fechas
    fecha_inicio_inasistencia = hoy
    fecha_fin_inasistencia = hoy

    if len(fechas) == 2: # caso de que nos den un rango de fechas preciso
        fecha_inicio_inasistencia, fecha_fin_inasistencia = fechas
        duracion_dias = (fecha_fin_inasistencia - fecha_inicio_inasistencia).days + 1
        observaciones = f"{duracion_dias} días de ausencia"
    elif len(fechas) == 1: # caso que nos den solo un rango de dias
        fecha_inicio_inasistencia = fechas[0]
        fecha_fin_inasistencia = fechas[0]
        observaciones = "1 día de ausencia"
    elif dias: # se calcula a partir del tiempo hoy
        fecha_inicio_inasistencia = hoy
        fecha_fin_inasistencia = hoy + timedelta(days=dias-1)
        observaciones = f"{dias} días de ausencia"
    else: # no hay fechas visibles en el mensaje
        fecha_inicio_inasistencia = hoy
        fecha_fin_inasistencia = hoy
        observaciones = "no hay fecha de inasistencia especificada, contactar con el empleado"

    # estructura postgreSQL
    insert_sql = f"""
INSERT INTO inasistencias (categoria, motivo, fecha_emision, fecha_inicio_inasistencia, fecha_fin_inasistencia, observaciones)
VALUES ('{categoria}', '{motivo}', CURRENT_DATE, '{fecha_inicio_inasistencia}', '{fecha_fin_inasistencia}', '{observaciones}');
""".strip()

    return insert_sql

#  Bucle de mensaje
print("Escribe un mensaje de ausencia del empleado.")
print("Se generará un INSERT PostgreSQL con motivo resumido, fechas y observaciones.")
print("Escribe 'salir' para terminar.\n")


# parte temporal
while True:
    entrada = input("Mensaje del empleado: ")
    if entrada.lower() in ["salir", "exit", "quit"]: # opciones para salir
        print("Hasta luego!")
        break
    
    sql = generar_insert_postgres(entrada)
    print("\n🔹 INSERT generado para PostgreSQL:\n")
    print(sql)
    print("\n" + "-"*100 + "\n")
