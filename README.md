# 🐉 RedShenlong :: PyNet Scanner — v2.0 "DRAGONFIRE"

![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Deps](https://img.shields.io/badge/dependencias-cero-success.svg)
![Status](https://img.shields.io/badge/Status-Security%20Research-red.svg)

Escáner de reconocimiento de red de alto rendimiento escrito en Python puro. La versión **2.0 "DRAGONFIRE"** convierte el antiguo escáner de puertos en una **consola de auditoría completa**: detecta el servicio que corre en cada puerto, extrae su producto y versión desde el banner, y evalúa **vulnerabilidades conocidas** — todo dentro de una interfaz de terminal truecolor con la identidad roja de **[redshenlong.com](https://redshenlong.com)**.

Sigue siendo **100% biblioteca estándar**: no necesita `nmap`, `rich`, ni ningún paquete externo. El motor gráfico (degradados, cajas, barra de progreso en vivo, banner animado) está construido a mano con códigos ANSI.

## 📸 Demostración de Funcionamiento

 <img src="img/test.png" width="400">

---

## 🛠️ Características Principales

### Interfaz "super hacker" roja
* **Motor truecolor propio:** banner animado con degradado de sangre a brasa, paneles con bordes de caja, y una **barra de progreso en vivo** con porcentaje, puertos/segundo, contador de abiertos y ETA.
* **Identidad RedShenlong:** paleta roja de la marca en toda la consola y en el informe HTML exportable.
* **Degradado adaptativo:** detecta si la salida es una terminal real y desactiva el color automáticamente al redirigir a un archivo (`NO_COLOR` soportado).

### Motor de escaneo con esteroides
* **3 modos de escaneo:** `RÁPIDO` (≈100 puertos top), `COMPLETO` (1-65535) y `PERSONALIZADO` (ej. `22,80,443,8000-8100`).
* **Multithreading:** `ThreadPoolExecutor` con hasta 600 hilos.
* **Reconocimiento del objetivo:** resolución DNS, **DNS inverso**, latencia por ICMP y **estimación de SO por TTL**.

### Inteligencia: servicio, versión y vulnerabilidades
* **Detección de servicio:** base de datos de ~150 puertos + `/etc/services`, con reclasificación automática si un puerto "raro" responde HTTP.
* **Banner grabbing:** sondas específicas por protocolo (HTTP, Redis, Memcached, Elasticsearch…), **negociación TLS** en puertos cifrados con lectura del certificado (CN, emisor, caducidad, versión de protocolo).
* **Fingerprint de versión:** +30 patrones (OpenSSH, Apache, nginx, IIS, vsftpd, Exim, Samba, PostgreSQL, Redis…).
* **Motor de vulnerabilidades heurístico:** cruza servicio + versión contra CVEs y malas configuraciones conocidas (p. ej. `CVE-2021-41773` en Apache 2.4.49/50, backdoor de `vsftpd 2.3.4`, `EternalBlue` en SMB, `BlueKeep` en RDP, Docker/Mongo/Elastic/Redis sin autenticación, TLS obsoleto, certificados caducados…), con **puntuación de riesgo** por severidad.

### Informes profesionales
* **Feed en vivo:** cada puerto abierto aparece en la terminal **en el momento en que se detecta** (con su servicio, versión y riesgo), encima de la barra de progreso.
* **Tabla final detallada** con banner, hallazgos de vulnerabilidad y resumen ejecutivo con medidor de riesgo.
* **Exportación triple opcional:** `JSON` + `TXT` + **informe HTML con la marca roja**. Al exportar, la herramienta **te pregunta la carpeta de destino** (Enter para la de por defecto `./reportes`, o escribe la ruta que quieras).

### Seguridad y ética integradas
* **Confirmación de autorización obligatoria** antes de cada escaneo.
* Cierre limpio ante `Ctrl+C`.

## 🚀 Guía de Uso

No requiere instalación de dependencias.

```bash
git clone https://github.com/RedShenlong/PyNet-Scanner.git
cd PyNet-Scanner
python pynet_scanner.py
```

El asistente te pedirá el objetivo, confirmará tu autorización, y te dejará elegir el modo de escaneo. Al terminar podrás exportar el informe (se guarda en `reportes/`).

> **Consejo:** para colores nítidos usa una terminal con soporte truecolor (Kitty, Alacritty, Foot, WezTerm, etc.).

## ⚠️ DESCARGO DE RESPONSABILIDAD (DISCLAIMER)
**IMPORTANTE**: Este proyecto tiene fines estrictamente educativos, de investigación y de auditoría **autorizada**. El escaneo de servicios y la detección de vulnerabilidades contra sistemas sin **permiso explícito y por escrito** del propietario es ilegal y puede acarrear consecuencias penales. El análisis de vulnerabilidades es **heurístico** (basado en versión/banner) y debe confirmarse manualmente; puede producir falsos positivos o negativos. El autor no se hace responsable del uso indebido de esta herramienta.
