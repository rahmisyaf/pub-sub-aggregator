*** Settings ***
Documentation    Test suite UTS Pub-Sub Log Aggregator (Idempotency, Dedup, Validation)
Library          RequestsLibrary
Library          Collections
Suite Setup      Create Session    aggregator    ${BASE_URL}

*** Variables ***
${BASE_URL}      http://127.0.0.1:8081
${TOPIC}         robot.test.topic
${EVENT_ID}      robot-uuid-999
${TIMESTAMP}     2026-04-21T10:00:00Z

*** Test Cases ***
Test 01: Publish Event Valid
    [Documentation]    Memastikan endpoint /publish bisa menerima JSON dengan skema Batch yang benar
    ${nested_payload}=    Create Dictionary    status=ok
    ${event}=      Create Dictionary    topic=${TOPIC}    event_id=${EVENT_ID}    timestamp=${TIMESTAMP}    source=robot-test    payload=${nested_payload}
    ${batch}=      Create List    ${event}
    
    ${response}=   POST On Session    aggregator    /publish    json=${batch}
    Status Should Be    200    ${response}

Test 02: Idempotency (Kirim Duplikat)
    [Documentation]    Kirim event yang sama persis, pastikan sistem mengenali dan menolak duplikatnya
    ${nested_payload}=    Create Dictionary    status=ok
    ${event}=      Create Dictionary    topic=${TOPIC}    event_id=${EVENT_ID}    timestamp=${TIMESTAMP}    source=robot-test    payload=${nested_payload}
    ${batch}=      Create List    ${event}
    
    # Tembak duplikat
    ${response}=   POST On Session    aggregator    /publish    json=${batch}
    Status Should Be    200    ${response}
    Sleep    1s
    
    # Verifikasi counter duplikat bertambah
    ${response_stats}=   GET On Session    aggregator    /stats
    Status Should Be    200    ${response_stats}
    ${stats}=      Set Variable    ${response_stats.json()}
    Should Be True    ${stats['duplicate_dropped']} >= 1

Test 03: Cek Data Tersimpan (Durable Store)
    [Documentation]    Memastikan data event benar-benar masuk dan bisa ditarik dari database SQLite
    ${response}=   GET On Session    aggregator    /events    params=topic=${TOPIC}
    Status Should Be    200    ${response}
    ${events}=     Set Variable    ${response.json()}
    Should Not Be Empty    ${events}

Test 04: Publish Multiple Events (Batching)
    [Documentation]    Memastikan sistem bisa memproses lebih dari 1 event dalam satu kali request
    ${nested}=     Create Dictionary    info=batch-test
    ${event1}=     Create Dictionary    topic=${TOPIC}    event_id=batch-001    timestamp=${TIMESTAMP}    source=robot    payload=${nested}
    ${event2}=     Create Dictionary    topic=${TOPIC}    event_id=batch-002    timestamp=${TIMESTAMP}    source=robot    payload=${nested}
    ${batch}=      Create List    ${event1}    ${event2}
    
    ${response}=   POST On Session    aggregator    /publish    json=${batch}
    Status Should Be    200    ${response}

Test 05: Validasi Gagal (Missing Topic)
    [Documentation]    Memastikan API menolak request (422) jika field wajib 'topic' tidak dikirim
    ${nested}=     Create Dictionary    info=missing-topic
    # Sengaja tidak memasukkan key 'topic'
    ${event}=      Create Dictionary    event_id=err-001    timestamp=${TIMESTAMP}    source=robot    payload=${nested}
    ${batch}=      Create List    ${event}
    
    # expected_status=422 memberitahu Robot bahwa kita memang berharap ini gagal
    ${response}=   POST On Session    aggregator    /publish    json=${batch}    expected_status=422
    Status Should Be    422    ${response}

Test 06: Validasi Gagal (Missing Event ID)
    [Documentation]    Memastikan API menolak request (422) jika 'event_id' tidak dikirim (Penting untuk Idempotency)
    ${nested}=     Create Dictionary    info=missing-id
    # Sengaja tidak memasukkan key 'event_id'
    ${event}=      Create Dictionary    topic=${TOPIC}    timestamp=${TIMESTAMP}    source=robot    payload=${nested}
    ${batch}=      Create List    ${event}
    
    ${response}=   POST On Session    aggregator    /publish    json=${batch}    expected_status=422
    Status Should Be    422    ${response}

Test 07: Retrieve Data Topic Kosong
    [Documentation]    Memastikan pencarian pada topic yang tidak pernah ada mengembalikan list kosong, bukan error 500
    ${response}=   GET On Session    aggregator    /events    params=topic=topic.hantu.tidak.ada
    Status Should Be    200    ${response}
    ${events}=     Set Variable    ${response.json()}
    Should Be Empty    ${events}