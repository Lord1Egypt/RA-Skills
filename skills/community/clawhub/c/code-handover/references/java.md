# Java 저장소 인수인계

`survey`의 Java 후보에서 빌드 선언, 시작 클래스, 웹 진입점, JSP 뷰, 저장 계층, 이벤트·배치 파일을 확인한다. 경로와 클래스 이름은 탐색 후보로 사용하고, 업무 책임과 연결은 선언이나 호출을 열어 판단한다.

## 업무 지도부터 만들 때

- Maven은 루트 `pom.xml`에서 멀티모듈 집계, 부모 POM 상속, 실제 모듈 의존성을 각각 확인한다. Gradle은 `settings.gradle[.kts]`에서 포함한 프로젝트를 보고 각 모듈의 빌드 파일에서 의존성을 확인한다. 실행 단위는 시작 클래스, 웹 배포 선언, 빌드 플러그인 등 해당 근거를 찾은 경우에만 표시한다. [Maven POM 공식 문서](https://maven.apache.org/pom.html)
- Spring 애플리케이션의 시작 클래스나 설정에서 컴포넌트 등록 범위를 확인한다. Servlet/JSP 저장소는 `WEB-INF/web.xml`이나 Servlet 등록을 먼저 본다. 파일 이름이 보여주는 후보를 바탕으로 업무 도메인을 제시하고, 넓은 요청에서는 구현 추적 전에 사용자의 선택을 기다린다.

## 혼합 스택의 탐색 순서

범위 선택 뒤 `web-trace`(별칭 `java-trace`)에 선택한 화면·서버·매퍼 파일이나 기능 디렉터리를 넘긴다. 결과는 파일, 줄, 종류, 코드 발췌를 가진 후보 목록이다. 한 파일에 같은 동작이 여러 개 있으면 요청 ID, 경로, 메서드, 바인딩 이름을 조합해 관련 후보를 좁힌다.

| 발견한 단서 | 다음 확인 지점 |
|---|---|
| JSP·HTML의 form, Thymeleaf의 `th:action`, 별도 submit 버튼의 `formaction` | 폼 method, context path, URL 변수 및 서버 매핑. JavaScript가 기본 제출을 가로채면 이벤트 핸들러까지 본다. |
| 브라우저의 fetch·Axios·jQuery 요청, 외부 스크립트 | 호출 인수, HTTP 메서드, 공통 클라이언트의 base URL, 서버에서 받는 DTO 필드를 대조한다. 정적 HTML이나 SPA 파일만으로 Java 사용을 추정하지 않는다. |
| Nuxt 화면의 상대 `$fetch` 요청 | `web-links`에서 호출 줄·기준 경로·Spring 매핑을 대조한다. 미확인 요청은 표시된 변수 선언과 선택한 `nuxt.config`를 열어 서버 렌더링과 브라우저의 경로를 각각 기록한다. |
| Servlet 매핑, Spring MVC·JAX-RS 애너테이션 | Servlet 이름·클래스와 URL 패턴, 또는 애너테이션의 import와 클래스·메서드 경로를 조합한다. 필터나 재작성 설정이 경로에 영향을 주면 해당 설정을 확인한다. |
| MyBatis XML·애너테이션·SQL Provider | Java 인터페이스와 statement 식별자, `include`나 동적 분기, provider 코드의 파라미터를 따라간다. |
| Spring Data JPA·EntityManager | 메서드 이름으로 파생된 쿼리, 직접 작성한 JPQL·native SQL, 엔티티 상태 변경 중 실제로 사용한 경로를 확인한다. 프로필별 저장 구현이 여러 개면 선택 조건을 남긴다. |
| JDBC·JdbcTemplate·SQL 파일 | 실제 호출이 사용하는 SQL 상수·문장, 바인딩 순서와 변경 건수를 추적한다. 스키마와 마이그레이션은 테이블 정의의 근거로 쓴다. |
| 스케줄러나 메시지 리스너 | 화면 없이 시작하는 흐름도 같은 방식으로 페이로드나 배치 키부터 저장까지 추적한다. |

XML과 HTML 요소는 파서로 읽고, Java·클라이언트 스크립트·SQL에서는 정해진 패턴으로 단서를 수집한다. 커스텀 애너테이션, 클라이언트 래퍼, 동적으로 조합한 URL·SQL, 레거시 템플릿은 주변 소스와 설정을 직접 읽는다. 도구의 후보가 비어 있으면 기존 리터럴 검색과 발췌를 사용한다.

## 선택한 업무를 따라갈 때

기간·수량·등급처럼 Java 상수가 결과를 결정하면 호출 파일의 import에서 선언 타입을 확인하고 두 파일을 `web-links --java-constants`로 조사한다. `java_constant` 후보는 타입을 명시한 대문자 필드 참조와 선택한 최상위 타입의 `static final` 선언을 연결한다. 선언 값과 사용 분기를 직접 읽고 하나의 업무 설명에 둘 다 기록한다. 정적 import, 중첩 타입, 외부 설정값은 심볼 검색으로 확인한다.

1. **요청 또는 화면.** Spring MVC에서는 클래스의 `@RequestMapping`과 메서드 매핑을 조합해 HTTP 메서드와 경로를 확인한다. Servlet/JSP에서는 `web.xml`이나 `@WebServlet`의 URL 매핑, JSP의 form action 또는 화면 요청, 처리기와 실제 뷰 연결을 대조한다. [Spring MVC 공식 문서](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-requestmapping.html)
2. **실제 구현과 조건.** 컨트롤러가 사용하는 서비스·인터페이스를 찾고, 구현 후보가 여러 개면 스프링 빈(bean) 선언·`@Qualifier`·프로필 설정 중 저장소에서 확인되는 근거로 연결한다. 요청 ID와 입력값이 업무 조건과 상태 변경에 어떻게 쓰이는지 확인한다.
3. **저장과 데이터.** MyBatis는 Java 메서드를 XML의 `namespace`와 statement `id`에 연결한 뒤 파라미터, SQL 조건, 변경 컬럼을 확인한다. JPA는 엔티티 매핑, Repository 메서드·쿼리, 저장·변경 코드, 스키마나 마이그레이션을 대조한다. 호출로 확인한 상태 변경과 실제 커밋 시점은 트랜잭션 근거를 기준으로 기록한다. [MyBatis 공식 문서](https://mybatis.org/mybatis-3/sqlmap-xml.html)
4. **업무 경계.** 이벤트 발행에서 이벤트 타입이나 토픽, 페이로드와 등록된 소비자를 확인한다. 런타임 프로필에 따른 연결이나 외부 소비자가 소스에서 확인되지 않으면 마지막으로 확인한 호출을 제시한다. 테스트 코드는 관련 조건의 근거로 쓰고, 실제 실행 결과는 관찰한 경우에만 기록한다.
