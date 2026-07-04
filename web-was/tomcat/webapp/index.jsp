<%@ page contentType="text/html; charset=UTF-8" %>
<%
    // 어느 WAS 노드가 응답했는지 + 세션 동작 확인용 샘플 앱
    String node = System.getenv("NODE_NAME");
    if (node == null) node = "unknown";

    // 세션 카운터 — 라운드로빈 vs ip_hash에서 값이 어떻게 달라지는지 관찰
    Integer count = (Integer) session.getAttribute("count");
    count = (count == null) ? 1 : count + 1;
    session.setAttribute("count", count);
%>
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><title>web-was lab</title></head>
<body style="font-family: monospace;">
  <h1>infra-lab-web-was</h1>
  <p>응답 노드: <b><%= node %></b></p>
  <p>세션 ID: <%= session.getId().substring(0, 8) %>...</p>
  <p>이 세션의 방문 횟수: <b><%= count %></b></p>
  <hr>
  <p>관찰 포인트: 새로고침하며 응답 노드와 방문 횟수를 보라.
     라운드로빈이면 노드가 번갈아 나오고 <b>세션 카운터가 노드마다 따로 논다</b>
     (Tomcat 로컬 세션이므로). ip_hash를 켜면 노드가 고정되고 카운터가 이어진다.</p>
</body>
</html>
