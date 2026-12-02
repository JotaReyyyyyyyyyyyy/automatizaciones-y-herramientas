/* Motor compartido por la CLI y el menú opcional de Google Sheets. */
function textoFicha(valor, nombre, obligatorio = true) {
  if (!obligatorio && (valor === undefined || valor === null)) return '';
  if (typeof valor !== 'string') throw new Error(nombre + ' debe ser texto.');
  const limpio = valor.trim();
  if (obligatorio && !limpio) throw new Error('Falta ' + nombre + '.');
  if (limpio.length > 3000) throw new Error(nombre + ' supera 3.000 caracteres.');
  return limpio;
}

function grupoFicha(valor, nombre) {
  if (!valor || typeof valor !== 'object' || Array.isArray(valor)) {
    throw new Error('Se necesita el grupo ' + nombre + '.');
  }
  return valor;
}

function listaFicha(valor, nombre, obligatorio = false) {
  if (!obligatorio && valor === undefined) return [];
  if (!Array.isArray(valor) || valor.length > 60 || (obligatorio && !valor.length)) {
    throw new Error('Revisa la lista ' + nombre + '.');
  }
  return valor.map(item => textoFicha(item, nombre));
}

function validarFicha(datos) {
  grupoFicha(datos, 'ficha');
  const negocio = grupoFicha(datos.negocio, 'negocio');
  const contacto = grupoFicha(datos.contacto, 'contacto');
  const encargo = grupoFicha(datos.encargo, 'encargo');
  const atencion = grupoFicha(datos.atencion === undefined ? {} : datos.atencion, 'atencion');
  const permiso = grupoFicha(datos.autorizacion, 'autorizacion');
  if (permiso.acepta !== true) throw new Error('Se requiere autorización expresa para guardar la ficha.');
  const codigo = textoFicha(negocio.codigo, 'código del negocio');
  if (!/^[a-z0-9][a-z0-9-]{0,59}$/.test(codigo)) {
    throw new Error('El código admite 1 a 60 letras minúsculas, números y guiones.');
  }
  const materiales = listaFicha(datos.materiales, 'materiales');
  if (materiales.length > 11 || new Set(materiales.map(m => m.toLowerCase())).size !== materiales.length) {
    throw new Error('Se admiten hasta once materiales con nombres distintos.');
  }
  for (const nombre of materiales) {
    if (!/^[\p{L}\p{N}][\p{L}\p{N} ._-]{0,90}\.(?:pdf|png|jpe?g|txt)$/iu.test(nombre) ||
        /^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(nombre) || nombre.includes('..')) {
      throw new Error('Material inválido. Usa un nombre simple de archivo PDF, PNG, JPG o TXT.');
    }
  }
  return {
    negocio: {
      codigo, nombre: textoFicha(negocio.nombre, 'nombre del negocio'), rubro: textoFicha(negocio.rubro, 'rubro'),
      descripcion: textoFicha(negocio.descripcion, 'descripción', false), oferta: listaFicha(negocio.oferta, 'oferta')
    },
    contacto: {
      nombre: textoFicha(contacto.nombre, 'contacto'), cargo: textoFicha(contacto.cargo, 'cargo', false),
      canal: textoFicha(contacto.canal, 'canal profesional')
    },
    atencion: {
      modalidad: textoFicha(atencion.modalidad, 'modalidad', false), horario: textoFicha(atencion.horario, 'horario', false)
    },
    encargo: {
      objetivo: textoFicha(encargo.objetivo, 'objetivo'), servicios: listaFicha(encargo.servicios, 'servicios', true),
      estilo: textoFicha(encargo.estilo, 'estilo', false), observaciones: textoFicha(encargo.observaciones, 'observaciones', false)
    },
    materiales,
    autorizacion: {
      acepta: true, responsable: textoFicha(permiso.responsable, 'quien autoriza'),
      alcance: textoFicha(permiso.alcance, 'alcance de la autorización')
    }
  };
}

function resumenFicha(ficha, archivosIncluidos) {
  const {negocio, contacto, atencion, encargo, materiales, autorizacion} = ficha;
  const lineas = [negocio.nombre, negocio.rubro, negocio.descripcion, '',
    'OFERTA', ...negocio.oferta.map(s => '• ' + s), '',
    'CONTACTO', [contacto.nombre, contacto.cargo].filter(Boolean).join(' · '), contacto.canal,
    '', 'ATENCIÓN', [atencion.modalidad, atencion.horario].filter(Boolean).join(' · ') || 'Por definir',
    '', 'ENCARGO', encargo.objetivo, ...encargo.servicios.map(s => '• ' + s), encargo.estilo, encargo.observaciones,
    '', archivosIncluidos ? 'MATERIALES ADJUNTOS' : 'MATERIALES DECLARADOS (referencias)',
    ...(materiales.length ? materiales : ['Sin materiales']), '',
    'AUTORIZACIÓN', autorizacion.responsable, autorizacion.alcance];
  return lineas.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n';
}

if (typeof module !== 'undefined') module.exports = {validarFicha, resumenFicha};
