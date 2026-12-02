/* En un script vinculado a Sheets, agregar este archivo y motor.js como Motor.gs. */
function onOpen() {
  SpreadsheetApp.getUi().createMenu('Fichas').addItem('Registrar JSON de la celda', 'registrarCelda').addToUi();
}

function registrarCelda() {
  const celda = SpreadsheetApp.getActiveRange();
  if (celda.getNumRows() !== 1 || celda.getNumColumns() !== 1) throw new Error('Selecciona una celda con una ficha JSON.');
  const ficha = validarFicha(JSON.parse(String(celda.getValue())));
  const raizId = PropertiesService.getScriptProperties().getProperty('CARPETA_FICHAS');
  if (!raizId) throw new Error('Configura la propiedad CARPETA_FICHAS con la carpeta privada de destino.');
  const json = JSON.stringify(ficha, null, 2);
  const bytes = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, json, Utilities.Charset.UTF_8);
  const version = 'ficha-' + bytes.map(b => ('0' + (b & 255).toString(16)).slice(-2)).join('').slice(0, 24);
  const bloqueo = LockService.getScriptLock();
  bloqueo.waitLock(10000);
  try {
    const raiz = DriveApp.getFolderById(raizId);
    const nombre = 'negocio-' + ficha.negocio.codigo;
    const previas = raiz.getFoldersByName(nombre);
    const negocio = previas.hasNext() ? previas.next() : raiz.createFolder(nombre);
    const revisiones = negocio.getFoldersByName(version);
    const carpeta = revisiones.hasNext() ? revisiones.next() : negocio.createFolder(version);
    // Si la operación anterior se interrumpió, completamos los archivos faltantes.
    if (!carpeta.getFilesByName('ficha.json').hasNext()) carpeta.createFile('ficha.json', json, 'application/json');
    if (!carpeta.getFilesByName('resumen.txt').hasNext()) carpeta.createFile('resumen.txt', resumenFicha(ficha, false), MimeType.PLAIN_TEXT);
    SpreadsheetApp.getActive().toast('Ficha registrada en ' + nombre);
  } finally {
    bloqueo.releaseLock();
  }
}
