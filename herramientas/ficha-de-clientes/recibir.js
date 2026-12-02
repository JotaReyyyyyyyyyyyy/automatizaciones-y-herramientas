'use strict';
const fs = require('node:fs/promises');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {createInterface} = require('node:readline/promises');
const {parseArgs} = require('node:util');
const {validarFicha, resumenFicha} = require('./motor.js');

async function entrevistar() {
  const terminal = createInterface({input: process.stdin, output: process.stdout});
  const pregunta = msg => terminal.question(msg + ': ');
  const lista = async msg => (await pregunta(msg)).split(',').map(s => s.trim()).filter(Boolean);
  try {
    const negocio = {codigo: await pregunta('Código estable del negocio (minúsculas y guiones)'),
      nombre: await pregunta('Nombre del negocio'), rubro: await pregunta('Rubro'), descripcion: await pregunta('Descripción breve (opcional)'),
      oferta: await lista('Productos o servicios del negocio (separados por coma)')};
    const contacto = {nombre: await pregunta('Contacto responsable'), cargo: await pregunta('Cargo (opcional)'), canal: await pregunta('Canal profesional')};
    const atencion = {modalidad: await pregunta('Modalidad de atención (opcional)'), horario: await pregunta('Horario (opcional)')};
    const encargo = {objetivo: await pregunta('Objetivo del encargo'), servicios: await lista('Servicios solicitados (separados por coma)'),
      estilo: await pregunta('Preferencias de estilo (opcional)'), observaciones: await pregunta('Observaciones (opcional)')};
    const materiales = await lista('Nombres de materiales (opcional, separados por coma)');
    const responsable = await pregunta('Nombre de quien autoriza');
    const alcance = await pregunta('Para qué se autoriza el uso de la información y materiales');
    const acepta = (await pregunta('¿Autoriza el registro con ese alcance? Escribe sí para confirmar')).trim().toLowerCase();
    return {negocio, contacto, atencion, encargo, materiales, autorizacion: {responsable, alcance, acepta: ['si', 'sí'].includes(acepta)}};
  } finally {
    terminal.close();
  }
}

async function leerMateriales(nombres, directorio) {
  const adjuntos = [];
  for (const nombre of nombres) {
    const origen = path.join(directorio, nombre);
    const estado = await fs.lstat(origen);
    if (!estado.isFile() || estado.size > 8 * 1024 * 1024) {
      throw new Error('Cada material debe ser un archivo regular de hasta 8 MiB: ' + nombre);
    }
    const contenido = await fs.readFile(origen);
    if (!contenido.length) throw new Error('El archivo está vacío: ' + nombre);
    const ext = path.extname(nombre).toLowerCase();
    const firma = {'.png': '89504e470d0a1a0a', '.jpg': 'ffd8ff', '.jpeg': 'ffd8ff', '.pdf': '255044462d'}[ext];
    if (firma && !contenido.subarray(0, firma.length / 2).equals(Buffer.from(firma, 'hex'))) {
      throw new Error('El contenido no coincide con la extensión: ' + nombre);
    }
    if (ext === '.txt') new TextDecoder('utf-8', {fatal: true}).decode(contenido);
    adjuntos.push({nombre, contenido});
  }
  return adjuntos;
}

async function guardar(ficha, directorioOrigen, destino) {
  const archivos = await leerMateriales(ficha.materiales, directorioOrigen);
  const manifest = archivos.map(({nombre, contenido}) => ({nombre, sha256: createHash('sha256').update(contenido).digest('hex')}));
  const hash = createHash('sha256').update(JSON.stringify([ficha, manifest])).digest('hex');
  const negocio = path.join(destino, 'negocio-' + ficha.negocio.codigo);
  await fs.mkdir(negocio, {recursive: true});
  const carpeta = path.join(negocio, 'ficha-' + hash.slice(0, 24));
  const temporal = await fs.mkdtemp(path.join(negocio, '.recepcion-'));
  try {
    await fs.writeFile(path.join(temporal, 'ficha.json'), JSON.stringify(ficha, null, 2) + '\n');
    await fs.writeFile(path.join(temporal, 'resumen.txt'), resumenFicha(ficha, true));
    if (archivos.length) {
      const material = path.join(temporal, 'materiales');
      await fs.mkdir(material);
      for (const {nombre, contenido} of archivos) await fs.writeFile(path.join(material, nombre), contenido);
    }
    try {
      await fs.rename(temporal, carpeta);
    } catch (error) {
      if (!['EEXIST', 'ENOTEMPTY', 'EPERM'].includes(error.code) ||
          !(await fs.stat(path.join(carpeta, 'ficha.json')).catch(() => null))?.isFile()) throw error;
      console.log('La misma ficha y sus materiales ya estaban registrados.');
    }
  } finally {
    await fs.rm(temporal, {force: true, recursive: true});
  }
  console.log(carpeta);
}

async function main() {
  const {values} = parseArgs({options: {
    entrada: {type: 'string'}, formulario: {type: 'boolean'}, salida: {type: 'string'},
    materiales: {type: 'string'}, ayuda: {type: 'boolean'}
  }});
  if (values.ayuda) {
    console.log('node recibir.js (--entrada ficha.json | --formulario) --salida carpeta [--materiales directorio]');
    return;
  }
  if (Boolean(values.entrada) === Boolean(values.formulario) || !values.salida) {
    throw new Error('Indica --entrada o --formulario y una carpeta --salida. Consulta --ayuda.');
  }
  const datos = values.formulario ? await entrevistar() : JSON.parse((await fs.readFile(values.entrada, 'utf8')).replace(/^\uFEFF/, ''));
  const ficha = validarFicha(datos);
  const origen = values.materiales || (values.entrada ? path.dirname(values.entrada) : '.');
  await guardar(ficha, origen, values.salida);
}

main().catch(error => { console.error('Error: ' + error.message); process.exitCode = 1; });
