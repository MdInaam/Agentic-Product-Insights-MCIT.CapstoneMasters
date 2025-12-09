INSERT INTO scrape_sessions (product_id, started_at, finished_at, status, total_posts_fetched, total_posts_filtered) VALUES (2, now() - interval '1 hour', now(), 'success', 10, 3);
