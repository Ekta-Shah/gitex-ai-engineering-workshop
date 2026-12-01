# Data Classification and Handling

Company data is classified into four levels: Public, Internal, Confidential and Restricted. Restricted data includes customer national ID numbers, payment card data and health records.

Restricted and Confidential data must be stored only in UAE-based infrastructure approved by the Information Security office. It must never be sent to external AI services or public chat tools without a signed data processing agreement.

Employees must encrypt Restricted data at rest using AES-256 and in transit using TLS 1.2 or higher. Access is reviewed every quarter. Any suspected exposure of Restricted data must be reported to the security team within 4 hours.
