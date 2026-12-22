# AAPlugin: Android Auto para BMW CIC HIGH

Plugin nativo que muestra **Android Auto por cable** en la pantalla de un BMW con **CIC HIGH**
(SH4, QNX 6.3.2). Sin hardware adicional ni cambio de pantalla: usa el DSP de vídeo del propio
CIC, el audio del coche, el mando iDrive y los botones del volante.

> [English version](README.md). Las guías están en inglés.

## Qué ofrece

* Vídeo 720p a 25 fps, decodificado en el DSP del CIC.
* Música, navegación y Asistente por los altavoces del coche; micrófono del coche.
* iDrive, botones del volante, cámara / PDC y posición GPS del coche.
* Conexión automática opcional. Las llamadas van por el Bluetooth del coche.

## Compatibilidad

**Solo CIC HIGH.** NBT, NBT EVO, CIC MID y CCC no están soportados. Las versiones de HmiMain y las
imágenes DSP soportadas están en las [tablas de compatibilidad](README.md#compatibility).

## Instalación

1. Copia el contenido de `AAPlugin-<versión>.zip` ([Releases](../../releases)) a la **raíz** de un
   pendrive FAT32. Deben estar `copie_scr.sh`, `AAP/`, `AAHU.CRT` y `AAHU.KEY` (certificado de
   head unit; si no vienen en el zip, añade los tuyos).
2. Enciende el coche **sin el pendrive** y espera a que el CIC haya **arrancado del todo**.
3. Mete el pendrive. El progreso se ve en pantalla.
4. No lo quites hasta que el CIC **se reinicie solo**.
5. Quita el pendrive, conecta el móvil y abre **Multimedia → Android Auto → Conectar**.

La codificación `REMOTE_HMI` del CIC debe estar en `aktiv`; si no, la entrada no aparece en el menú.

**➡ [Guía paso a paso con imágenes](docs/guide/install.md)**

## Guías

| | |
|---|---|
| [Instalación](docs/guide/install.md) | Instalar, actualizar, desinstalar |
| [Saber la versión del CIC](docs/guide/cic-version.md) | ¿Mi coche es compatible? |
| [E90 LCI, febrero de 2009](docs/guide/e90-lci-2009.md) | Qué comprobar en un CIC antiguo |
| [Uso](docs/guide/usage.md) | Página del plugin, botones, música |
| [Problemas](docs/guide/troubleshooting.md) | Mensajes de error, cómo informar de un fallo |
| [Ajustes opcionales](docs/guide/settings.md) | Imagen, GPS, teclas, volante a la derecha |
| [Añadir tu coche](docs/guide/new-car.md) | HmiMain o imagen DSP no soportados |
| [Compilar](docs/guide/building.md) | Herramientas, compilación, pruebas |

Documentación interna: [docs/](docs/README.md).

## Licencia

[PolyForm Noncommercial 1.0.0](LICENSE.md): uso gratuito para cualquier fin **no comercial**.
Venderlo, venderlo instalado o incluirlo en un producto o servicio de pago requiere permiso escrito
de [josemalm32](https://github.com/josemalm32). Ver [NOTICE.md](NOTICE.md).

## Aviso

Proyecto sin relación con BMW ni con Google. Modifica la flash del CIC y usa funciones internas.
Úsalo bajo tu responsabilidad y nunca manipules la pantalla mientras conduces.
