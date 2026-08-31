-- Field Mapper: Company/Sector reference database schema
-- Run this once in phpMyAdmin (or `mysql -u root -p < schema.sql`) to create the database and table.

CREATE DATABASE IF NOT EXISTS field_mapper CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE field_mapper;

CREATE TABLE IF NOT EXISTS companies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    canonical_name VARCHAR(255) NOT NULL,
    sector VARCHAR(150) DEFAULT '',
    normalized_key VARCHAR(255) NOT NULL,
    acronym_key VARCHAR(50) DEFAULT NULL,
    UNIQUE KEY uniq_normalized_key (normalized_key),
    KEY idx_acronym_key (acronym_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Optional: table for manual overrides (JioStar/Viacom18-style rules), so these can also
-- live in the database instead of being hardcoded in the HTML.
CREATE TABLE IF NOT EXISTS company_overrides (
    id INT AUTO_INCREMENT PRIMARY KEY,
    alias_normalized VARCHAR(255) NOT NULL,
    canonical_name VARCHAR(255) NOT NULL,
    sector VARCHAR(150) DEFAULT '',
    UNIQUE KEY uniq_alias (alias_normalized)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
