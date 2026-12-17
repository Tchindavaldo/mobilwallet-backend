-- pawaPay hors Cameroun (zone franc CFA : XAF et XOF). Le réseau de
-- aggregator_fee_rates n'est plus limité à 'mtn' | 'orange' : les autres
-- opérateurs utilisent leur code pawaPay en minuscules (ex. 'airtel_gab').
-- Taux : grille publique https://www.pawapay.io/fees (hors taxes, « tiered »),
-- à ajuster selon le contrat.
alter table aggregator_fee_rates drop constraint if exists aggregator_fee_rates_network_check;

insert into aggregator_fee_rates (aggregator, network, operation, rate) values
    ('pawapay', 'airtel_gab',   'deposit', 0.0200), ('pawapay', 'airtel_gab',   'payout', 0.0100),
    ('pawapay', 'moov_gab',     'deposit', 0.0220), ('pawapay', 'moov_gab',     'payout', 0.0160),
    ('pawapay', 'airtel_cog',   'deposit', 0.0400), ('pawapay', 'airtel_cog',   'payout', 0.0100),
    ('pawapay', 'mtn_momo_cog', 'deposit', 0.0400), ('pawapay', 'mtn_momo_cog', 'payout', 0.0100),
    ('pawapay', 'moov_ben',     'deposit', 0.0220), ('pawapay', 'moov_ben',     'payout', 0.0100),
    ('pawapay', 'mtn_momo_ben', 'deposit', 0.0220), ('pawapay', 'mtn_momo_ben', 'payout', 0.0150),
    ('pawapay', 'moov_civ',     'deposit', 0.0180), ('pawapay', 'moov_civ',     'payout', 0.0150),
    ('pawapay', 'mtn_momo_civ', 'deposit', 0.0180), ('pawapay', 'mtn_momo_civ', 'payout', 0.0130),
    ('pawapay', 'orange_civ',   'deposit', 0.0250), ('pawapay', 'orange_civ',   'payout', 0.0200),
    ('pawapay', 'free_sen',     'deposit', 0.0200), ('pawapay', 'free_sen',     'payout', 0.0150),
    ('pawapay', 'orange_sen',   'deposit', 0.0200), ('pawapay', 'orange_sen',   'payout', 0.0180)
on conflict (aggregator, network, operation) do nothing;
