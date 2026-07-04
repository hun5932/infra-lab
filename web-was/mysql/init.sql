-- 초기화 스크립트 — 컨테이너 첫 기동 시 1회 실행
-- 실습 포인트: docker exec로 접속해 확인, 백업(mysqldump)·복원 실습 대상

CREATE TABLE IF NOT EXISTS visit_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    node VARCHAR(32) NOT NULL COMMENT '응답 WAS 노드',
    visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO visit_log (node) VALUES ('init');
