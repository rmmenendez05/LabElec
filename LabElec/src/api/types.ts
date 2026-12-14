/**
 * Tipos de la API (/services/v1). Reflejan los DTOs del backend:
 * services/<modulo>/model.py y schemas.py. Fechas y horas llegan como texto ISO.
 */

// ------------------------------------------------------------------ auth
export type Rol = 'ADMIN' | 'PROFESOR' | 'ALUMNO';
export type TipoAdministrador = 'TECNICO' | 'RESPONSABLE';

export interface UsuarioPublico {
  id: string;
  email: string;
  nombre: string;
  apellidos: string;
  rol: Rol;
  activo: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  usuario: UsuarioPublico;
}

export interface RegistroAlumno {
  email: string;
  password: string;
  nombre: string;
  apellidos: string;
  grupo_id: string;
  curso?: string | null;
}

export interface CrearUsuario {
  email: string;
  password_temporal: string;
  nombre: string;
  apellidos: string;
  rol: Rol;
  datos_rol: Record<string, unknown>;
}

// ------------------------------------------------------------------ comunes
export type DiaSemana = 'LUNES' | 'MARTES' | 'MIERCOLES' | 'JUEVES' | 'VIERNES';

// ------------------------------------------------------------------ turnos (R1)
export interface MaterialRequerido {
  material_id: string;
  cantidad: number;
}

export interface Asignatura {
  id: string;
  codigo: string;
  nombre: string;
  curso: string | null;
  materiales_requeridos: MaterialRequerido[];
}

export interface Grupo {
  id: string;
  nombre: string;
  asignatura_id: string;
}

export interface Turno {
  id: string;
  asignatura_id: string;
  grupo_id: string;
  profesor_id: string;
  dia: DiaSemana;
  hora_inicio: string;
  hora_fin: string;
  puestos_ids: string[];
  asignatura_nombre: string | null;
  grupo_nombre: string | null;
  profesor_nombre: string | null;
}

export type CalendarioSemanal = Record<DiaSemana, Turno[]>;

export interface TurnoCrear {
  asignatura_id: string;
  grupo_id: string;
  profesor_id?: string;
  dia: DiaSemana;
  hora_inicio: string;
  hora_fin: string;
}

// ------------------------------------------------------------------ acceso libre (R2)
export type EstadoReserva = 'ACTIVA' | 'CANCELADA';

export interface FranjaLibre {
  id: string;
  dia: DiaSemana;
  hora_inicio: string;
  hora_fin: string;
  aforo_maximo: number;
  activa: boolean;
  descripcion: string | null;
}

export interface Reserva {
  id: string;
  franja_id: string;
  fecha: string;
  alumno_id: string;
  puesto_id: string | null;
  estado: EstadoReserva;
  creada_en: string;
  cancelada_en: string | null;
}

export interface Disponibilidad {
  franja: FranjaLibre;
  fecha: string;
  aforo_maximo: number;
  plazas_ocupadas: number;
  plazas_libres: number;
  puestos_libres: string[];
}

// ------------------------------------------------------------------ inventario (R3)
export type EstadoMaterial = 'DISPONIBLE' | 'STOCK_BAJO' | 'AGOTADO';
export type EstadoPrestamo = 'ACTIVO' | 'DEVUELTO';
export type EstadoReporte = 'PENDIENTE' | 'CONFIRMADO' | 'DESCARTADO';
export type MotivoAviso = 'STOCK_BAJO' | 'AGOTADO' | 'INSUFICIENTE_PARA_ASIGNATURA';

export interface Material {
  id: string;
  nombre: string;
  categoria: string;
  ubicacion: string;
  cantidad: number;
  defectuosos: number;
  prestados: number;
  stock_minimo: number;
  descripcion: string | null;
  activo: boolean;
  disponible: number;
  estado: EstadoMaterial;
}

export interface MaterialCrear {
  nombre: string;
  categoria: string;
  ubicacion: string;
  cantidad: number;
  stock_minimo: number;
  descripcion?: string | null;
}

export interface Prestamo {
  id: string;
  material_id: string;
  usuario_id: string;
  cantidad: number;
  estado: EstadoPrestamo;
  fecha_prestamo: string;
  fecha_devolucion_prevista: string | null;
  fecha_devolucion: string | null;
  registrado_por: string;
  observaciones: string | null;
  defectuosos_devueltos: number;
}

export interface ReporteDefecto {
  id: string;
  material_id: string;
  autor_id: string;
  cantidad: number;
  descripcion: string;
  estado: EstadoReporte;
  creado_en: string;
  resuelto_por: string | null;
  resuelto_en: string | null;
}

export interface AvisoStock {
  material: Material;
  motivos: MotivoAviso[];
  asignaturas: string[];
}

export interface NecesidadesAsignatura {
  asignatura_id: string;
  materiales: MaterialRequerido[];
}

// ------------------------------------------------------------------ puestos (R4)
export type EstadoPuesto = 'LIBRE' | 'OCUPADO' | 'RESERVADO' | 'AVERIADO';
export type EstadoIncidencia = 'NOTIFICADA' | 'EN_PARTE' | 'RESUELTA' | 'DESCARTADA';
export type EstadoParte = 'ABIERTO' | 'EN_REPARACION' | 'CERRADO';
export type Prioridad = 'BAJA' | 'MEDIA' | 'ALTA';

export interface Puesto {
  id: string;
  codigo: string;
  nombre: string | null;
  fila: number;
  columna: number;
  equipos: string[];
  estado: EstadoPuesto;
  activo: boolean;
  observaciones: string | null;
}

export interface PuestoEnMapa {
  puesto: Puesto;
  estado_actual: EstadoPuesto;
  turno_id: string | null;
  reserva_id: string | null;
}

export interface Incidencia {
  id: string;
  puesto_id: string;
  autor_id: string;
  descripcion: string;
  estado: EstadoIncidencia;
  parte_id: string | null;
  creada_en: string;
}

export interface ParteIncidente {
  id: string;
  puesto_id: string;
  titulo: string;
  descripcion: string;
  prioridad: Prioridad;
  estado: EstadoParte;
  incidencias_ids: string[];
  abierto_por: string;
  abierto_en: string;
  tecnico_id: string | null;
  puesto_inhabilitado: boolean;
  resolucion: string | null;
  cerrado_en: string | null;
}
