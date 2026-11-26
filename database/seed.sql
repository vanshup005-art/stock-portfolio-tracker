-- Demo data only. Trade prices are illustrative, not real market records.

INSERT INTO stock (symbol, company_name, exchange_code, sector) VALUES
('RELIANCE.NS',  'Reliance Industries Ltd',        'NSE', 'Energy'),
('TCS.NS',       'Tata Consultancy Services Ltd',  'NSE', 'IT'),
('INFY.NS',      'Infosys Ltd',                    'NSE', 'IT'),
('HDFCBANK.NS',  'HDFC Bank Ltd',                  'NSE', 'Banking'),
('ICICIBANK.NS', 'ICICI Bank Ltd',                 'NSE', 'Banking'),
('ITC.NS',       'ITC Ltd',                        'NSE', 'FMCG'),
('^NSEI',        'NIFTY 50 Index',                 'NSE', 'Index');

INSERT INTO portfolio (portfolio_name, base_currency) VALUES ('Demo Portfolio', 'INR');

INSERT INTO trade (portfolio_id, symbol, trade_type, quantity, price, fees, trade_date) VALUES
(1, 'RELIANCE.NS',  'BUY', 10, 2450.00, 20.00, '2025-01-15'),
(1, 'TCS.NS',       'BUY',  5, 3900.00, 20.00, '2025-01-20'),
(1, 'INFY.NS',      'BUY', 15, 1600.00, 20.00, '2025-02-03'),
(1, 'HDFCBANK.NS',  'BUY', 12, 1650.00, 20.00, '2025-02-10'),
(1, 'ITC.NS',       'BUY', 40,  440.00, 20.00, '2025-03-05'),
(1, 'INFY.NS',      'SELL', 5, 1750.00, 20.00, '2025-06-12');
