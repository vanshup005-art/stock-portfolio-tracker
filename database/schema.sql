-- ============================================================
-- Stock Portfolio Tracker - database schema
-- Works on H2 (MODE=MySQL, used for development) and MySQL 8.
-- No personal data (name, e-mail, phone, PAN) is stored anywhere.
-- ============================================================

CREATE TABLE IF NOT EXISTS stock (
    symbol          VARCHAR(20)   NOT NULL PRIMARY KEY,
    company_name    VARCHAR(100)  NOT NULL,
    exchange_code   VARCHAR(10)   NOT NULL,
    sector          VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS portfolio (
    id              BIGINT        AUTO_INCREMENT PRIMARY KEY,
    portfolio_name  VARCHAR(80)   NOT NULL,
    base_currency   VARCHAR(3)    NOT NULL DEFAULT 'INR',
    created_at      TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS trade (
    id              BIGINT        AUTO_INCREMENT PRIMARY KEY,
    portfolio_id    BIGINT        NOT NULL,
    symbol          VARCHAR(20)   NOT NULL,
    trade_type      VARCHAR(4)    NOT NULL,
    quantity        INT           NOT NULL,
    price           DECIMAL(12,2) NOT NULL,
    fees            DECIMAL(12,2) NOT NULL DEFAULT 0,
    trade_date      DATE          NOT NULL,
    CONSTRAINT fk_trade_portfolio FOREIGN KEY (portfolio_id) REFERENCES portfolio(id),
    CONSTRAINT fk_trade_stock     FOREIGN KEY (symbol)       REFERENCES stock(symbol),
    CONSTRAINT chk_trade_type     CHECK (trade_type IN ('BUY', 'SELL')),
    CONSTRAINT chk_trade_qty      CHECK (quantity > 0),
    CONSTRAINT chk_trade_price    CHECK (price > 0)
);

CREATE TABLE IF NOT EXISTS price_history (
    symbol          VARCHAR(20)   NOT NULL,
    price_date      DATE          NOT NULL,
    open_price      DECIMAL(12,2),
    high_price      DECIMAL(12,2),
    low_price       DECIMAL(12,2),
    close_price     DECIMAL(12,2) NOT NULL,
    volume          BIGINT,
    PRIMARY KEY (symbol, price_date),
    CONSTRAINT fk_price_stock FOREIGN KEY (symbol) REFERENCES stock(symbol)
);

CREATE TABLE IF NOT EXISTS signal_log (
    id              BIGINT        AUTO_INCREMENT PRIMARY KEY,
    symbol          VARCHAR(20)   NOT NULL,
    signal_date     DATE          NOT NULL,
    strategy        VARCHAR(30)   NOT NULL,
    signal_type     VARCHAR(4)    NOT NULL,
    confidence      DECIMAL(5,4),
    CONSTRAINT fk_signal_stock FOREIGN KEY (symbol) REFERENCES stock(symbol),
    CONSTRAINT chk_signal_type CHECK (signal_type IN ('BUY', 'SELL', 'HOLD'))
);

CREATE TABLE IF NOT EXISTS backtest_result (
    id               BIGINT        AUTO_INCREMENT PRIMARY KEY,
    symbol           VARCHAR(20)   NOT NULL,
    strategy         VARCHAR(30)   NOT NULL,
    start_date       DATE          NOT NULL,
    end_date         DATE          NOT NULL,
    strategy_return  DECIMAL(10,4),
    benchmark_return DECIMAL(10,4),
    sharpe_ratio     DECIMAL(10,4),
    max_drawdown     DECIMAL(10,4),
    num_trades       INT,
    run_at           TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_backtest_stock FOREIGN KEY (symbol) REFERENCES stock(symbol)
);
