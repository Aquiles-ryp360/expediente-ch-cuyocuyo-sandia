# Textos oficiales

Un archivo por norma, nombrado con el código del catálogo (`MATRIZ_NORMATIVA.md`):

- `<CODIGO>.pdf` — texto oficial (El Peruano, gob.pe, SPIJ, COES). Anotar en `FUENTES.md` la URL y la fecha de descarga.
- `<CODIGO>.txt` — `pdftotext -layout <CODIGO>.pdf <CODIGO>.txt`, para buscar con `grep -n`.

Si el PDF es escaneado (sin texto), pasarlo por OCR (`ocrmypdf -l spa`) antes de extraer.
Los PDF que entregue el usuario van aquí con el mismo esquema.
