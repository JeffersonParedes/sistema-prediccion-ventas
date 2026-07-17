-- Crear la base de datos
CREATE DATABASE IF NOT EXISTS sistema_ventas;
USE sistema_ventas;

-- 1. Tabla: empresas
CREATE TABLE IF NOT EXISTS empresas (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nombre VARCHAR(100) NOT NULL,
    ruc VARCHAR(20) UNIQUE NOT NULL,
    direccion VARCHAR(200),
    telefono VARCHAR(20),
    email VARCHAR(100),
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    activo BOOLEAN DEFAULT TRUE
);

-- 2. Tabla: categorias
CREATE TABLE IF NOT EXISTS categorias (
    id INT PRIMARY KEY AUTO_INCREMENT,
    empresa_id INT NOT NULL,
    nombre VARCHAR(50) NOT NULL,
    descripcion TEXT,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (empresa_id) REFERENCES empresas(id) ON DELETE CASCADE,
    UNIQUE KEY unique_categoria_empresa (empresa_id, nombre)
);

-- 3. Tabla: lotes
CREATE TABLE IF NOT EXISTS lotes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    empresa_id INT NOT NULL,
    codigo VARCHAR(50) NOT NULL,
    fecha_ingreso DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_caducidad DATE,
    proveedor VARCHAR(100),
    costo_total DECIMAL(10,2),
    activo BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (empresa_id) REFERENCES empresas(id) ON DELETE CASCADE,
    UNIQUE KEY unique_lote_empresa (empresa_id, codigo)
);

-- 4. Tabla: productos
CREATE TABLE IF NOT EXISTS productos (
    id INT PRIMARY KEY AUTO_INCREMENT,
    empresa_id INT NOT NULL,
    categoria_id INT NOT NULL,
    lote_id INT NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    codigo_barras VARCHAR(50) UNIQUE,
    precio_unitario DECIMAL(10,2) NOT NULL,
    stock INT NOT NULL DEFAULT 0,
    stock_minimo INT DEFAULT 5,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    activo BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (empresa_id) REFERENCES empresas(id) ON DELETE CASCADE,
    FOREIGN KEY (categoria_id) REFERENCES categorias(id),
    FOREIGN KEY (lote_id) REFERENCES lotes(id)
);

-- 5. Tabla: ventas
CREATE TABLE IF NOT EXISTS ventas (
    id INT PRIMARY KEY AUTO_INCREMENT,
    empresa_id INT NOT NULL,
    producto_id INT NOT NULL,
    cantidad INT NOT NULL CHECK (cantidad > 0),
    precio_unitario DECIMAL(10,2) NOT NULL,
    total DECIMAL(10,2) NOT NULL,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (empresa_id) REFERENCES empresas(id) ON DELETE CASCADE,
    FOREIGN KEY (producto_id) REFERENCES productos(id),
    INDEX idx_fecha_empresa (fecha, empresa_id)
);

-- Insertar datos de ejemplo
INSERT INTO empresas (nombre, ruc, direccion, telefono, email) VALUES
('TechSolutions SAC', '20512345678', 'Av. Principal 123', '987654321', 'info@techsolutions.com'),
('Comercial Import SRL', '20587654321', 'Calle Comercio 456', '987123456', 'ventas@comercialimport.com');

INSERT INTO categorias (empresa_id, nombre, descripcion) VALUES
(1, 'Electrónicos', 'Productos electrónicos y tecnológicos'),
(1, 'Oficina', 'Suministros de oficina'),
(2, 'Alimentos', 'Productos alimenticios'),
(2, 'Bebidas', 'Bebidas y refrescos');

INSERT INTO lotes (empresa_id, codigo, fecha_caducidad, proveedor, costo_total) VALUES
(1, 'LOTE-001-2024', '2025-12-31', 'Proveedor A', 5000.00),
(1, 'LOTE-002-2024', '2026-06-30', 'Proveedor B', 3000.00),
(2, 'LOTE-001-2024', '2024-12-31', 'Proveedor C', 2000.00);

INSERT INTO productos (empresa_id, categoria_id, lote_id, nombre, codigo_barras, precio_unitario, stock) VALUES
(1, 1, 1, 'Laptop HP', '1234567890123', 2500.00, 10),
(1, 1, 1, 'Mouse Logitech', '1234567890124', 45.00, 25),
(1, 2, 2, 'Papel Bond A4', '1234567890125', 15.00, 100),
(2, 3, 3, 'Arroz Premium', '1234567890126', 8.50, 50),
(2, 4, 3, 'Jugo Natural', '1234567890127', 5.00, 30);