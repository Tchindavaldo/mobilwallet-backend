-- pawaPay hors zone franc CFA (RDC en USD, Kenya, Mozambique, Rwanda,
-- Sierra Leone, Ouganda, Zambie). Les montants sont convertis depuis le XAF
-- (aggregators/pawapay/fx.py) ; les taux de frais restent en pourcentage.
-- Source : grille publique https://www.pawapay.io/fees (hors taxes, « tiered »).
-- Grilles à paliers sans pourcentage unique (Kenya, Ouganda en retrait, Zambie en
-- dépôt) : estimation prudente, à ajuster selon le contrat.
insert into aggregator_fee_rates (aggregator, network, operation, rate) values
    ('pawapay', 'airtel_cod',        'deposit', 0.0320), ('pawapay', 'airtel_cod',        'payout', 0.0216),
    ('pawapay', 'orange_cod',        'deposit', 0.0300), ('pawapay', 'orange_cod',        'payout', 0.0100),
    ('pawapay', 'vodacom_mpesa_cod', 'deposit', 0.0250), ('pawapay', 'vodacom_mpesa_cod', 'payout', 0.0200),
    ('pawapay', 'mpesa_ken',         'deposit', 0.0200), ('pawapay', 'mpesa_ken',         'payout', 0.0200),
    ('pawapay', 'vodacom_moz',       'deposit', 0.0457), ('pawapay', 'vodacom_moz',       'payout', 0.0202),
    ('pawapay', 'airtel_rwa',        'deposit', 0.0250), ('pawapay', 'airtel_rwa',        'payout', 0.0100),
    ('pawapay', 'mtn_momo_rwa',      'deposit', 0.0310), ('pawapay', 'mtn_momo_rwa',      'payout', 0.0200),
    ('pawapay', 'orange_sle',        'deposit', 0.0330), ('pawapay', 'orange_sle',        'payout', 0.0215),
    ('pawapay', 'airtel_oapi_uga',   'deposit', 0.0250), ('pawapay', 'airtel_oapi_uga',   'payout', 0.0200),
    ('pawapay', 'mtn_momo_uga',      'deposit', 0.0300), ('pawapay', 'mtn_momo_uga',      'payout', 0.0200),
    ('pawapay', 'airtel_oapi_zmb',   'deposit', 0.0250), ('pawapay', 'airtel_oapi_zmb',   'payout', 0.0100),
    ('pawapay', 'mtn_momo_zmb',      'deposit', 0.0250), ('pawapay', 'mtn_momo_zmb',      'payout', 0.0200),
    ('pawapay', 'zamtel_zmb',        'deposit', 0.0250), ('pawapay', 'zamtel_zmb',        'payout', 0.0200)
on conflict (aggregator, network, operation) do nothing;
